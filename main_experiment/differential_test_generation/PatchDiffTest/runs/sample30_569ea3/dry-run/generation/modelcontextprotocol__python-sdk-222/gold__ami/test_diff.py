import pytest
from pydantic import AnyUrl

from mcp import types
from mcp.server.fastmcp import Context, FastMCP
from mcp.server.lowlevel import Server
from mcp.server.lowlevel.helper_types import ReadResourceContents


@pytest.mark.anyio
async def test_fastmcp_read_resource_template_returns_single_content():
    """Patch 1 returns a scalar for a resolved template; Patch 2 wraps it in a list."""
    app = FastMCP('template')

    @app.resource(
        'resource://users/{user_id}/posts/{post_id}', mime_type='text/markdown'
    )
    def post(user_id: str, post_id: str) -> str:
        return f'Post {post_id} by user {user_id}'

    result = await app.read_resource('resource://users/123/posts/456')

    assert result == ReadResourceContents(
        content='Post 456 by user 123', mime_type='text/markdown'
    )


@pytest.mark.anyio
async def test_context_read_resource_binary_returns_single_content():
    """Context exposes the scalar binary resource in Patch 1, not Patch 2's list."""
    app = FastMCP('binary')

    @app.resource('test://binary', mime_type='application/octet-stream')
    def binary() -> bytes:
        return b'\x00\xffpayload'

    context = Context(fastmcp=app)
    result = await context.read_resource(AnyUrl('test://binary'))

    assert result == ReadResourceContents(
        content=b'\x00\xffpayload', mime_type='application/octet-stream'
    )


@pytest.mark.anyio
async def test_server_read_resource_accepts_single_content():
    """A single ReadResourceContents is accepted by Patch 1 and rejected by Patch 2."""
    server = Server('single')

    @server.read_resource()
    async def read(uri: AnyUrl):
        return ReadResourceContents(content='single', mime_type='text/plain')

    uri = AnyUrl('test://single')
    request = types.ReadResourceRequest(
        method='resources/read', params=types.ReadResourceRequestParams(uri=uri)
    )
    result = await server.request_handlers[types.ReadResourceRequest](request)

    assert result.root.contents == [
        types.TextResourceContents(uri=uri, mimeType='text/plain', text='single')
    ]


@pytest.mark.anyio
async def test_server_read_resource_accepts_multipart_iterator():
    """Patch 2 converts a mixed text/binary iterator; Patch 1 rejects the iterator."""
    server = Server('multipart')

    @server.read_resource()
    async def read(uri: AnyUrl):
        return iter([
            ReadResourceContents(content='heading', mime_type='text/markdown'),
            ReadResourceContents(content=b'\x00\xff', mime_type='application/octet-stream'),
        ])

    uri = AnyUrl('test://multi')
    request = types.ReadResourceRequest(
        method='resources/read', params=types.ReadResourceRequestParams(uri=uri)
    )
    result = await server.request_handlers[types.ReadResourceRequest](request)

    assert result.root.contents == [
        types.TextResourceContents(uri=uri, mimeType='text/markdown', text='heading'),
        types.BlobResourceContents(
            uri=uri, mimeType='application/octet-stream', blob='AP8='
        ),
    ]
