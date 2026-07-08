from __future__ import annotations

from typing import Any

import httpx

from app.domain.entities import Task
from app.settings import Settings

GITHUB_GRAPHQL_URL = "https://api.github.com/graphql"


class GitHubTaskTracker:
    def __init__(self, settings: Settings, project_node_id: str = "") -> None:
        self._settings = settings
        self._project_node_id = project_node_id
        self._repository_id: str | None = None
        self._client = httpx.Client(
            headers={
                "Authorization": f"Bearer {settings.gh_token}",
                "Content-Type": "application/json",
            },
            timeout=30.0,
        )

    def _repo_id(self) -> str:
        if self._repository_id is None:
            self._repository_id = self._fetch_repository_id()
        return self._repository_id

    def _fetch_repository_id(self) -> str:
        query = """
        query GetRepoId($owner: String!, $name: String!) {
          repository(owner: $owner, name: $name) { id }
        }
        """
        variables = {"owner": self._settings.gh_repo_owner, "name": self._settings.gh_repo_name}
        payload = self._post_graphql(query, variables)
        repo = (payload.get("data") or {}).get("repository")
        if not repo or not repo.get("id"):
            raise RuntimeError(
                f"GitHub repository not found: {self._settings.gh_repo_owner}/{self._settings.gh_repo_name}"
            )
        return repo["id"]

    def _post_graphql(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        response = self._client.post(GITHUB_GRAPHQL_URL, json={"query": query, "variables": variables})
        response.raise_for_status()
        payload: dict[str, Any] = response.json()
        if payload.get("errors"):
            raise RuntimeError(f"GitHub GraphQL error: {payload['errors']}")
        return payload

    def create(self, task: Task) -> Task:
        query = """
        mutation CreateIssue($repoId: ID!, $title: String!, $body: String!) {
          createIssue(input: {repositoryId: $repoId, title: $title, body: $body}) {
            issue { id number }
          }
        }
        """
        variables = {
            "repoId": self._repo_id(),
            "title": task.title,
            "body": task.description or "Created by Task Management Agent.",
        }
        payload = self._post_graphql(query, variables)
        node_id = payload["data"]["createIssue"]["issue"]["id"]
        return task.model_copy(update={"id": node_id, "github_node_id": node_id})

    def update_status(self, task_id: str, status: str) -> None:
        query = """
        mutation UpdateStatus($projectId: ID!, $itemId: ID!, $name: String!) {
          updateProjectV2ItemFieldValue(
            input: {
              projectId: $projectId
              itemId: $itemId
              fieldId: null
              value: { singleSelectOptionName: $name }
            }
          ) {
            projectItem { id }
          }
        }
        """
        variables = {
            "projectId": self._project_node_id or "",
            "itemId": task_id,
            "name": status,
        }
        self._post_graphql(query, variables)


def bootstrap_project(settings: Settings) -> str:
    client = httpx.Client(
        headers={
            "Authorization": f"Bearer {settings.gh_token}",
            "Content-Type": "application/json",
        },
        timeout=30.0,
    )
    query = """
    query GetProject($owner: String!, $number: Int!) {
      repository(owner: $owner, number: $number) {
        projectsV2(first: 1) { nodes { id title } }
      }
    }
    """
    variables = {"owner": settings.gh_repo_owner, "number": 1}
    response = client.post(GITHUB_GRAPHQL_URL, json={"query": query, "variables": variables})
    response.raise_for_status()
    payload: dict[str, Any] = response.json()
    if payload.get("errors"):
        raise RuntimeError(f"GitHub GraphQL error: {payload['errors']}")
    nodes = payload["data"]["repository"]["projectsV2"]["nodes"]
    if not nodes:
        raise RuntimeError("No GitHub Project v2 found on repository. Create one on the web first.")
    return nodes[0]["id"]