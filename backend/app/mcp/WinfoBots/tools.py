"""
WinfoBots Database Tools
Standalone functions for querying invoice data from Oracle Database
Can be used directly without MCP server
"""

import json
import logging
from typing import List, Dict
from app.mcp.WinfoBots import config
from app.core.database import OracleDatabase

# Configure logging
logger = logging.getLogger(__name__)


def get_invoice_count(
    status: str = None,
    supplier_name: str = None,
    date: str = None,
    date_range: str | List[str] = None
) -> int:
    """
    Get the count of invoices based on the provided filters.
    
    Args:
        status: Status of the invoice
        supplier_name: Name of the supplier
        date: Specific date of the invoice
        date_range: Range of dates like [28-JUN-2025, 30-JUL-2025] or predefined range like 'today', 'last_7_days', etc.

    Returns:
        Count of invoices matching the filters

    Examples:
        - get_invoice_count(status="Created", supplier_name="ABC Corp")
        - get_invoice_count(date_range="last_month")
    """
    filters = {}
    if status:
        filters['status'] = status.upper()
    if supplier_name:
        filters['supplier_name'] = supplier_name.upper()
    if date:
        filters['invoice_date'] = date.upper()
    if date_range and isinstance(date_range, list):
        filters['invoice_date'] = f"BETWEEN TO_DATE('{date_range[0]}', 'DD-MON-YYYY') AND TO_DATE('{date_range[1]}', 'DD-MON-YYYY')"
    elif date_range and isinstance(date_range, str):
        range_filter = config.config.get("date_filter", {}).get(date_range.lower())
        if range_filter:
            filters["invoice_date"] = range_filter.replace("column_name", 'INVOICE_DATE')

    # Build WHERE clause
    conditions = []
    for k, v in filters.items():
        if 'BETWEEN' in str(v) or 'TRUNC' in str(v) or '>=' in str(v):
            # Date range condition - use as-is
            conditions.append(f"{v}")
        else:
            # Text/status condition - use LIKE
            conditions.append(f"UPPER({k}) LIKE '%{v}%'")
    
    filter_clause = ' AND '.join(conditions) if conditions else '1=1'
    
    try:
        db = OracleDatabase.get_connection()
        cursor = db.cursor()

        query = f'''
        SELECT COUNT(*) FROM IA_INVOICE_HEADER_FUSION
        WHERE {filter_clause}
        '''

        cursor.execute(query)
        result = cursor.fetchone()
        count = result[0] if result else 0

        cursor.close()
        OracleDatabase.release_connection(db)

        return count
    except Exception as e:
        logger.error(f"Exception occurred while fetching invoice count: {e}")
        return 0


def get_invoices(
    status: str = None,
    supplier_name: str = None,
    date: str = None,
    date_range: str | List[str] = None,
) -> List[Dict]:
    """
    Get the invoices based on the provided filters.

    Args:
        status: Status of the invoice
        supplier_name: Name of the supplier
        date: specific date of the invoice
        date_range: Range of dates like [28-JUN-2025, 30-JUN-2025] or predefined range like 'yesterday', 'last_week', etc.
    
    Returns:
        List of invoices matching the filters with fields:
        - HEADER_ID: Invoice header ID
        - INVOICE_NUMBER: Invoice number
        - SUPPLIER_NAME: Supplier name
        - INVOICE_DATE: Invoice date
        - INVOICE_AMOUNT: Invoice amount
        - STATUS: Invoice status

    Examples:
        - get_invoices(status="Created", date_range="this_week")
        - get_invoices(supplier_name="ABC Technologies", date_range="today")
    """
    filters = {}
    if status:
        filters['status'] = status.upper()
    if supplier_name:
        filters['supplier_name'] = supplier_name.upper()
    if date:
        filters['invoice_date'] = date.upper()
    if date_range and isinstance(date_range, list):
        filters['invoice_date'] = f"BETWEEN TO_DATE('{date_range[0]}', 'DD-MON-YYYY') AND TO_DATE('{date_range[1]}', 'DD-MON-YYYY')"
    elif date_range and isinstance(date_range, str):
        range_filter = config.config.get('date_filter', {}).get(date_range.lower())
        if range_filter:
            filters['invoice_date'] = range_filter.replace('column_name', 'INVOICE_DATE')

    # Build WHERE clause
    conditions = []
    for k, v in filters.items():
        if 'BETWEEN' in str(v) or 'TRUNC' in str(v) or '>=' in str(v):
            # Date range condition - use as-is
            conditions.append(f"{v}")
        else:
            # Text/status condition - use LIKE
            conditions.append(f"UPPER({k}) LIKE '%{v}%'")
    
    filter_clause = ' AND '.join(conditions) if conditions else '1=1'
    
    try:
        db = OracleDatabase.get_connection()
        cursor = db.cursor()

        query = f'''
        SELECT HEADER_ID, INVOICE_NUMBER, SUPPLIER_NAME, INVOICE_DATE, INVOICE_AMOUNT, STATUS
        FROM IA_INVOICE_HEADER_FUSION
        WHERE {filter_clause}
        '''
        
        cursor.execute(query)
        columns = [col[0] for col in cursor.description]
        results = []
        for row in cursor.fetchall():
            results.append(dict(zip(columns, row)))

        cursor.close()
        OracleDatabase.release_connection(db)

        return results
    except Exception as e:
        logger.error(f"Exception occurred while fetching invoices: {e}")
        return []


def get_error_messages(
    process_name: str,
    id: int
) -> str:
    """
    Get the error messages for the process and ID.
    
    Args:
        process_name: Name of the process
        id: Process ID
        
    Returns:
        Semicolon-separated error messages or 'No errors found.'
    """
    if not process_name or not id:
        return "Please provide process_name and id"
    
    process_name_pattern = '%'.join(process_name.upper().split())

    try:
        db = OracleDatabase.get_connection()
        cursor = db.cursor()

        query = f'''
        SELECT LISTAGG(ERROR_MESSAGE, '; ') WITHIN GROUP 
        (ORDER BY ERROR_MESSAGE) AS ERRORS
        FROM WB_PROCESS_ERR_MSG WHERE 
        PROCESS_NAME LIKE '%{process_name_pattern}%'
        AND PROCESS_ID={id}
        '''

        cursor.execute(query)
        result = cursor.fetchone()
        errors = result[0] if result and result[0] else 'No errors found.'

        cursor.close()
        OracleDatabase.release_connection(db)

        return errors
    except Exception as e:
        logger.error(f"Exception while fetching error messages: {e}")
        return f"Error: {str(e)}"


def approve_invoice(
    id: int = None,
    invoice_number: str = None
) -> str:
    """
    Approve the invoice for the given ID or invoice number.
    
    Args:
        id: Invoice header ID (optional)
        invoice_number: Invoice number (optional)
        
    Returns:
        JSON string with status and message
    """
    if not id and not invoice_number:
        return json.dumps({
            "status": "error",
            "message": "Either ID or Invoice Number must be provided."
        })
    
    conditions = []
    if id:
        conditions.append(f"HEADER_ID = {id}")
    if invoice_number:
        conditions.append(f"INVOICE_NUMBER = '{invoice_number}'")

    filter_clause = ' AND '.join(conditions)

    try:
        db = OracleDatabase.get_connection()
        cursor = db.cursor()

        query = f"""
        UPDATE IA_INVOICE_HEADER_FUSION SET STATUS = 'PENDING CREATION'
        WHERE {filter_clause}
        """

        cursor.execute(query)
        db.commit()

        cursor.close()
        OracleDatabase.release_connection(db)

        return json.dumps({
            "status": "success",
            "message": "Invoice approved successfully."
        })
    except Exception as e:
        logger.error(f"Exception while approving invoice: {e}")
        return json.dumps({
            "status": "error",
            "message": str(e)
        })
