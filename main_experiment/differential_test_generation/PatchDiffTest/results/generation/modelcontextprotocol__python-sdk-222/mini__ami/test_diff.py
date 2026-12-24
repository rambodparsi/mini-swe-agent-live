import base64

import pytest
from pydantic import AnyUrl

from mcp import types
from mcp.server.fastmcp import Context, FastMCP
from mcp.server.fastmcp.resources.base import Resource
from mcp.server.fastmcp.resources.types import FunctionResource
from mcp.server.lowlevel import Server
from mcp.server.lowlevel.helper_types import ReadResourceContents


@pytest.fixture
def anyio_backend():
    return 'asyncio'


@pytest.mark.anyio
async def test_FunctionResource_read_explicit_item():
    """Patch 1 preserves an explicit item rather than converting it to JSON."""
    item = ReadResourceContents(content='hello', mime_type='text/html')
    resource = FunctionResource(uri=AnyUrl('test://single'), fn=lambda: item)
    assert await resource.read() is item


@pytest.mark.anyio
async def test_FunctionResource_read_empty_sequence():
    """Patch 1 preserves an empty content sequence instead of JSON text."""
    resource = FunctionResource(uri=AnyUrl('test://empty'), fn=lambda: [])
    assert await resource.read() == []


@pytest.mark.anyio
async def test_FastMCP_read_resource_explicit_mime():
    """Patch 1 forwards a custom resource's explicit item without rewrapping it."""
    item = ReadResourceContents(content=b'\x00\xff', mime_type='image/png')

    class ExplicitResource(Resource):
        async def read(self):
            return item

    server = FastMCP('explicit-resource')
    server.add_resource(ExplicitResource(uri=AnyUrl('test://explicit'), mime_type='text/plain'))
    result = await server.read_resource('test://explicit')
    assert result is item
    assert result.mime_type == 'image/png'


@pytest.mark.anyio
async def test_Context_read_resource_content_tuple():
    """Patch 1 propagates a tuple of content items through Context unchanged."""
    server = FastMCP('context-resource')
    items = (
        ReadResourceContents(content='first', mime_type='text/plain'),
        ReadResourceContents(content='second', mime_type='text/html'),
    )

    @server.resource('test://tuple')
    def content():
        return items

    context = Context(fastmcp=server)
    assert await context.read_resource('test://tuple') is items


@pytest.mark.anyio
async def test_Server_read_resource_generator():
    """Patch 1 translates a generator of text and binary content into protocol entries."""
    server = Server('generator-resource')

    @server.read_resource()
    async def read(uri):
        return (item for item in (
            ReadResourceContents(content='hello', mime_type='text/html'),
            ReadResourceContents(content=b'\x00\xff', mime_type='application/octet-stream'),
        ))

    request = types.ReadResourceRequest(
        method='resources/read',
        params=types.ReadResourceRequestParams(uri=AnyUrl('test://generated')),
    )
    result = await server.request_handlers[types.ReadResourceRequest](request)
    assert result.root.contents == [
        types.TextResourceContents(uri=request.params.uri, text='hello', mimeType='text/html'),
        types.BlobResourceContents(
            uri=request.params.uri,
            blob=base64.b64encode(b'\x00\xff').decode('ascii'),
            mimeType='application/octet-stream',
        ),
    ]


@pytest.mark.anyio
async def test_Server_read_resource_empty_iterable():
    """Patch 1 accepts an empty iterable as a successful zero-content resource."""
    server = Server('empty-resource')

    @server.read_resource()
    async def read(uri):
        return iter(())

    request = types.ReadResourceRequest(
        method='resources/read',
        params=types.ReadResourceRequestParams(uri=AnyUrl('test://empty')),
    )
    result = await server.request_handlers[types.ReadResourceRequest](request)
    assert result.root.contents == []
