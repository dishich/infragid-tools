"""Integration check over stdio, without network or credentials."""
import asyncio
import sys
import json
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    server = Path(__file__).with_name('server.py').resolve()
    async with stdio_client(StdioServerParameters(command=sys.executable, args=[str(server)])) as (read, write):
        async with ClientSession(read, write) as client:
            await client.initialize()
            assert {t.name for t in (await client.list_tools()).tools} == {'find_guide', 'estimate', 'gpu_session'}
            for term in ('Minecraft', 'n8n', 'GPU'):
                result = await client.call_tool('find_guide', {'words': term})
                assert not result.isError and result.content and 'infragid.ru/' in result.content[0].text
            data = dict(profile='L4', hours=3, disk_gb=100)
            result = await client.call_tool('estimate', data)
            assert not result.isError and json.loads(result.content[0].text)['estimate_rub'] > 0
            data['hours'] = -1
            assert (await client.call_tool('estimate', data)).isError
            for start, billed in [("18:50", 2), ("19:05", 1)]:
                result = await client.call_tool("gpu_session", {"start": start, "minutes": 20})
                assert not result.isError and json.loads(result.content[0].text)["billed_hours"] == billed
            assert (await client.call_tool("gpu_session", {"start": "99:00", "minutes": 20})).isError
            print('MCP OK')

if __name__ == '__main__':
    asyncio.run(main())
