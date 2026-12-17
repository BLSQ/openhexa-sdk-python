"""OpenHexaClient implementation for GraphQL API interaction."""

import logging
from typing import Any

import httpx

from openhexa.graphql.graphql_client import Client, GraphQLClientGraphQLMultiError
from openhexa.utils.session import get_user_agent


class AuthenticationError(GraphQLClientGraphQLMultiError):
    """The API refused the token: it is invalid, revoked or expired.

    It extends the client's GraphQL error, so code that catches that one keeps working.
    """

    def __str__(self) -> str:
        """Explain the refusal instead of repeating the server's message."""
        return (
            "OpenHEXA refused the token: it is invalid, revoked or expired. "
            "In a pipeline, the token stops working once the run has finished."
        )


def is_unauthenticated(errors: list[dict[str, Any]]) -> bool:
    """Whether the API refused the request for lack of a valid token."""
    return any((error.get("extensions") or {}).get("code") == "UNAUTHENTICATED" for error in errors)


class BaseOpenHexaClient(Client):
    """OpenHexaClient is a class that provides methods to interact with the OpenHexa GraphQL API."""

    def __init__(self, url: str, token: str, verify: bool = True):
        """Initialize the OpenHexaClient with the OpenHexa API URL and headers.

        Args:
            url: GraphQL API URL.
            token: Authentication token.
            verify: Whether to verify SSL certificates.
        """
        self.token = token
        headers = {
            "User-Agent": get_user_agent(),
            "Authorization": f"Bearer {self.token}",
        }
        http_client = httpx.Client(headers=headers, verify=verify)
        super().__init__(
            url=url,
            headers=headers,
            http_client=http_client,
        )
        logging.getLogger("httpx").setLevel(
            logging.WARNING
        )  # HTTPX logs queries by default, we disable them here with WARNING level

    def get_data(self, response: httpx.Response) -> dict[str, Any]:
        """Return the data of a response, raising AuthenticationError when the token is refused."""
        try:
            return super().get_data(response)
        except GraphQLClientGraphQLMultiError as e:
            if is_unauthenticated([error.orginal or {} for error in e.errors]):
                raise AuthenticationError(errors=e.errors, data=e.data) from e
            raise
