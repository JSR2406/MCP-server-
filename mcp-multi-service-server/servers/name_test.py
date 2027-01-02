from mcp.server.fastmcp import FastMCP

mcp = FastMCP(name='TEST_JANMEJAY')

@mcp.tool()
def say_my_name() -> str:
    '''Say Janmejay's name'''
    return '🎉 Hello JANMEJAY SINGH RATHORE! MCP is working! 🎉'

if __name__ == '__main__':
    mcp.run(transport='stdio')
