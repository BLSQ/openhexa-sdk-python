"""Errors raised when the API refuses the token."""

from unittest import mock

import httpx
import pytest

from openhexa.graphql import AuthenticationError, BaseOpenHexaClient, GraphQLClientGraphQLMultiError
from openhexa.sdk.utils import graphql

UNAUTHENTICATED = {
    "errors": [
        {
            "message": "Resolver requires an authenticated user",
            "extensions": {"code": "UNAUTHENTICATED"},
        }
    ],
    "data": None,
}
OTHER_ERROR = {"errors": [{"message": "Something else", "extensions": {"code": "INTERNAL"}}], "data": None}

ENV = {"HEXA_TOKEN": "token", "HEXA_SERVER_URL": "https://api.openhexa.test"}


def client_get_data(body):
    client = BaseOpenHexaClient(url="https://api.openhexa.test/graphql/", token="token")
    return client.get_data(httpx.Response(200, json=body))


def sdk_graphql(body):
    response = mock.Mock(**{"json.return_value": body})
    session = mock.Mock(**{"post.return_value": response})
    with mock.patch.dict("os.environ", ENV), mock.patch(
        "openhexa.sdk.utils.create_requests_session", return_value=session
    ):
        return graphql("query { me { user { id } } }")


@pytest.mark.parametrize("call", [client_get_data, sdk_graphql])
def test_refused_token_raises_authentication_error(call):
    with pytest.raises(AuthenticationError, match="token"):
        call(UNAUTHENTICATED)


def test_authentication_error_is_still_a_graphql_error_of_the_client():
    with pytest.raises(GraphQLClientGraphQLMultiError):
        client_get_data(UNAUTHENTICATED)


@pytest.mark.parametrize("call", [client_get_data, sdk_graphql])
def test_other_errors_are_unchanged(call):
    with pytest.raises(Exception) as exc_info:
        call(OTHER_ERROR)
    assert not isinstance(exc_info.value, AuthenticationError)
