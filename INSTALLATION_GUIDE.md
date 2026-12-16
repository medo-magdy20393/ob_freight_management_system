# Freight Management Module - Installation Guide

## Issues Fixed (January 10, 2026)

### Critical Fixes Applied:

1. **Fixed Invalid Email in Manifest**
   - Changed: `'email': "info@alogix tech"` (invalid - contains space)
   - To: `'email': 'info@alogixtech.com'`
   - This was causing manifest validation errors

2. **Fixed Menu Definition Order Issue**
   - **Problem**: `menu_freight_root` was defined in `freight_order.xml` but referenced by files loaded earlier (`freight_port.xml`, `custom_clearance.xml`)
   - **Solution**: Created new `views/freight_menu.xml` with root menu definitions
   - **Result**: All menu references now work correctly

3. **Added Missing Dependency**
   - Added `'uom'` to depends list (required for container UOM fields)

4. **Fixed Data File Format**
   - Updated sequence configuration in `freight_order_data.xml`
   - Changed float values to use `eval` attribute
   - Fixed sequence prefix/suffix format for Odoo 18 compatibility

5. **Fixed CSV File Format**
   - Removed trailing blank line from `ir.model.access.csv`
   - This prevents CSV parsing errors

## Installation Instructions for Customer:

### Prerequisites:
Ensure these modules are installed in Odoo:
- base (installed by default)
- product
- account  
- hr
- uom

### Installation Steps:

1. **Stop Odoo Server**
   ```
   Stop the Odoo service completely
   ```

2. **Copy Module**
   ```
   Place the module folder in: C:\Program Files\Odoo 18.0.20251204\server\addons\
   Or in your custom addons path
   ```

3. **Update Addons List**
   - Start Odoo server
   - Login as admin
   - Go to Apps
   - Click "Update Apps List" in the menu
   - Confirm the update

4. **Install Module**
   - Search for "Freight Management"
   - Click Install

### If Installation Still Fails:

1. **Check Server Logs**
   - Look in: `C:\Program Files\Odoo 18.0.20251204\server\odoo.log`
   - Or check console output if running from terminal

2. **Verify Dependencies**
   Run this SQL query in your database:
   ```sql
   SELECT name, state FROM ir_module_module 
   WHERE name IN ('base', 'product', 'account', 'hr', 'uom');
   ```
   All should show `state = 'installed'`

3. **Check File Permissions**
   Ensure the Odoo user has read access to all module files

4. **Database Issues**
   If upgrading from a previous version:
   - Uninstall the old version first
   - Restart Odoo server
   - Update apps list
   - Install new version

## Technical Changes Summary:

### Files Modified:
- `__manifest__.py` - Fixed email, added uom dependency, added menu file to data list
- `data/freight_order_data.xml` - Fixed sequence format and float field syntax
- `security/ir.model.access.csv` - Removed trailing blank line
- `views/freight_order.xml` - Removed duplicate menu definition
- `views/freight_port.xml` - Removed duplicate menu definition

### Files Created:
- `views/freight_menu.xml` - Centralized menu definitions
- `validate_module.py` - Module validation script (development tool)

## Testing Checklist:

After installation, verify:
- [ ] Module appears in Apps menu
- [ ] "Freight Management" menu appears in main menu bar
- [ ] Can create new Freight Order
- [ ] Can access Configuration submenu
- [ ] Can create Ports, Containers, Routes
- [ ] Can create Custom Clearance
- [ ] Reports generate correctly

## Support:

If issues persist, provide:
1. Complete error message from server log
2. Odoo version (should be 18.0)
3. List of installed modules
4. Database backend (PostgreSQL version)

---
Module Version: 18.0.1.0.0
Last Updated: 2026-01-10
