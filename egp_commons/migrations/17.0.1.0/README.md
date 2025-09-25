# EGP Commons Module - Odoo 13 to Odoo 17 Migration

This directory contains migration scripts and documentation for migrating the EGP Commons module from Odoo 13 to Odoo 17.

## Migration Overview

The migration process involved updating code patterns, API usage, view definitions, and JavaScript components to be compatible with Odoo 17's architecture and conventions.

## Files in this Directory

- `migration_log.md`: Detailed log of all changes made during the migration process
- `post-migration.py`: Script that runs after module update to ensure data consistency
- `test_migration.py`: Test script to verify migration changes
- `README.md`: This file

## Key Changes

1. **Python Code Updates**:
   - Updated manifest file version to Odoo 17 format (17.0.1.0.0)
   - Added `store=True` parameter to computed fields
   - Added assets section to manifest file

2. **JavaScript Updates**:
   - Created new OWL-compatible JavaScript file
   - Updated asset loading mechanism
   - Improved code documentation

3. **XML View Updates**:
   - Updated view attributes to Odoo 17 syntax
   - Changed `string` attributes to `name` attributes
   - Updated asset loading in templates

4. **Migration Scripts**:
   - Added post-migration script to ensure data consistency
   - Created tests to verify migration changes

## Testing

The migration changes have been tested using the test script located at `egp_commons/migrations/17.0.1.0/test_migration.py`. This test verifies:

- Computed fields are properly stored
- Manifest version is correctly updated to Odoo 17 format
- Field computation works correctly

## Next Steps

After applying these migration changes, it's recommended to:

1. Run the module's tests to verify functionality
2. Manually test key workflows
3. Check for any performance issues
4. Verify all scheduled actions (crons) work correctly

## References

- [Odoo 17 Migration Guide](https://www.odoo.com/documentation/17.0/developer/reference/upgrade_api.html)
- [OWL Framework Documentation](https://github.com/odoo/owl)
- [Odoo 17 JavaScript Reference](https://www.odoo.com/documentation/17.0/developer/reference/frontend/javascript.html)