"""
WinfoBots MCP Server Package
Provides tools for invoice management and Oracle Database operations
"""

# Import from tools module (standalone functions, no MCP server initialization)
from app.mcp.WinfoBots.tools import (
    get_invoice_count,
    get_invoices,
    get_error_messages,
    approve_invoice
)

__all__ = [
    'get_invoice_count',
    'get_invoices',
    'get_error_messages',
    'approve_invoice'
]
