'''
WinfoBots MCP Server Module
Wraps the WinfoBots tools as FastMCP server endpoints
'''

import os
import json
import logging
from typing import Annotated, List, Dict, Optional
from pathlib import Path
from fastmcp import FastMCP

# Import the actual tool functions
from app.mcp.WinfoBots import tools

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastMCP server
mcp = FastMCP(
    name="winfobots-database-server",
    dependencies=["oracledb", "redis"]
)


@mcp.tool
def get_invoice_count(
    status: str = None,
    supplier_name: str = None,
    date: str = None,
    date_range: str | List[str] = None
) -> int:
    '''
    Get the count of invoices based on the provided filters.
    Args:
    - status: Status of the invoice
    - supplier_name: Name of the supplier
    - date: Specific date of the invoice
    - date_range: Range of dates like [28-JUN-2025, 30-JUL-2025] or predefined range like 'today', 'last_7_days', etc.

    Returns:
    - Count of invoices matching the filters

    Examples:
    - get_invoice_count(status="Created", supplier_name="ABC Corp")
    - get_invoice_count(date_range="last_month")    
    '''
    return tools.get_invoice_count(status, supplier_name, date, date_range)


@mcp.tool
def get_invoices(
    status: str = None,
    supplier_name: str = None,
    date: str = None,
    date_range: str | List[str] = None,
) -> List[Dict]:
    '''
    Get the invoices based on the provided filters.

    Args:
    - status: Status of the invoice
    - supplier_name: Name of the supplier
    - date: specific date of the invoice
    - date_range: Range of dates like [28-JUN-2025, 30-JUN-2025] or predefined range like 'yesterday', 'last_week', etc.
    
    Returns:
    - List of invoices matching the filters
    {
        "HEADER_ID": 1,
        "INVOICE_NUMBER": "INV-001",
        "SUPPLIER_NAME": "ABC Corp",
        "INVOICE_DATE": "10-JAN-2026",
        "INVOICE_AMOUNT": 1000.00,
        "STATUS": "CREATED"
    }
    Examples:
    - get_invoices(status="Created", date_range="this_week")
    - get_invoices(supplier_name="ABC Technologies", date_range="today")
    '''
    return tools.get_invoices(status, supplier_name, date, date_range)


@mcp.tool
def get_error_messages(
    process_name: str,
    id: int
) -> str:
    '''
    Get the error messages for the process and ID.
    '''
    return tools.get_error_messages(process_name, id)


@mcp.tool
def approve_invoice(
    id: int = None,
    invoice_number: str = None
) -> str:
    '''
    Approve the invoice for the given ID or invoice number.
    '''
    return tools.approve_invoice(id, invoice_number)
    
