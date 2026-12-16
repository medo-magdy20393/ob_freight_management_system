#!/usr/bin/env python3
"""
Odoo Module Validation Script
This script validates the module structure and identifies potential issues.
"""

import os
import xml.etree.ElementTree as ET
import csv
from pathlib import Path

def validate_xml_file(filepath):
    """Validate XML file syntax"""
    try:
        ET.parse(filepath)
        return True, None
    except ET.ParseError as e:
        return False, str(e)
    except Exception as e:
        return False, str(e)

def validate_csv_file(filepath):
    """Validate CSV file"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            # Check for trailing newlines
            if content.endswith('\n\n'):
                return False, "File has multiple trailing newlines"
            
            # Check CSV structure
            f.seek(0)
            reader = csv.reader(f)
            rows = list(reader)
            
            if len(rows) < 2:
                return False, "CSV file has less than 2 rows (header + data)"
            
            header_cols = len(rows[0])
            for i, row in enumerate(rows[1:], start=2):
                if row and len(row) != header_cols:
                    return False, f"Row {i} has {len(row)} columns, expected {header_cols}"
                    
        return True, None
    except Exception as e:
        return False, str(e)

def check_manifest(base_path):
    """Check manifest file"""
    manifest_path = os.path.join(base_path, '__manifest__.py')
    print("\n=== Checking __manifest__.py ===")
    
    try:
        with open(manifest_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Check for syntax
        compile(content, manifest_path, 'exec')
        
        # Execute to get manifest dict
        namespace = {}
        exec(content, namespace)
        
        # The manifest should be the first dict in the file
        manifest = None
        for value in namespace.values():
            if isinstance(value, dict) and 'name' in value:
                manifest = value
                break
        
        if not manifest:
            print("✗ Could not parse manifest dictionary")
            return False
        
        print(f"✓ Module: {manifest.get('name')}")
        print(f"✓ Version: {manifest.get('version')}")
        print(f"✓ Dependencies: {', '.join(manifest.get('depends', []))}")
        
        # Check if data files exist
        print("\n=== Checking Data Files ===")
        for data_file in manifest.get('data', []):
            full_path = os.path.join(base_path, data_file)
            if os.path.exists(full_path):
                print(f"✓ {data_file} exists")
                
                # Validate XML files
                if data_file.endswith('.xml'):
                    valid, error = validate_xml_file(full_path)
                    if not valid:
                        print(f"  ✗ XML ERROR: {error}")
                    else:
                        print(f"  ✓ Valid XML")
                
                # Validate CSV files
                elif data_file.endswith('.csv'):
                    valid, error = validate_csv_file(full_path)
                    if not valid:
                        print(f"  ✗ CSV ERROR: {error}")
                    else:
                        print(f"  ✓ Valid CSV")
            else:
                print(f"✗ {data_file} NOT FOUND")
        
        return True
    except Exception as e:
        print(f"✗ Error reading manifest: {e}")
        import traceback
        traceback.print_exc()
        return False

def check_python_files(base_path):
    """Check Python files for syntax errors"""
    print("\n=== Checking Python Files ===")
    
    model_path = os.path.join(base_path, 'model')
    wizard_path = os.path.join(base_path, 'wizard')
    
    python_files = []
    for path in [model_path, wizard_path]:
        if os.path.exists(path):
            for root, dirs, files in os.walk(path):
                for file in files:
                    if file.endswith('.py') and file != '__pycache__':
                        python_files.append(os.path.join(root, file))
    
    for py_file in python_files:
        rel_path = os.path.relpath(py_file, base_path)
        try:
            with open(py_file, 'r', encoding='utf-8') as f:
                content = f.read()
            compile(content, py_file, 'exec')
            print(f"✓ {rel_path}")
        except SyntaxError as e:
            print(f"✗ {rel_path}: Line {e.lineno}: {e.msg}")
        except Exception as e:
            print(f"✗ {rel_path}: {e}")

def main():
    base_path = os.path.dirname(os.path.abspath(__file__))
    print(f"Validating module at: {base_path}")
    print("=" * 60)
    
    # Check manifest and data files
    check_manifest(base_path)
    
    # Check Python files
    check_python_files(base_path)
    
    print("\n" + "=" * 60)
    print("Validation complete!")
    print("\nIf all checks pass but installation still fails:")
    print("1. Check if customer has all required dependencies installed")
    print("2. Try upgrading the module instead of installing fresh")
    print("3. Check Odoo server logs for the complete error message")
    print("4. Ensure customer's Odoo version matches yours (18.0)")

if __name__ == '__main__':
    main()
