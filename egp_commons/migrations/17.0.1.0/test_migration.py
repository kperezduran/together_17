# -*- coding: utf-8 -*-

from odoo.tests import common
import random
import string
from datetime import timedelta
from odoo import fields

class TestMigration(common.TransactionCase):
    """Test cases for the migration from Odoo 13 to Odoo 17."""

    def setUp(self):
        super(TestMigration, self).setUp()
        # Get models
        self.PledgeVote = self.env['egp.pledge.vote']
        
    def test_computed_fields_store(self):
        """Test that computed fields are properly stored."""
        # Generate random data for testing
        email = ''.join(random.choice(string.ascii_lowercase) for _ in range(10)) + '@example.com'
        verification_token = ''.join(random.choice(string.digits) for _ in range(6))
        
        # Create a test pledge vote
        pledge = self.PledgeVote.create({
            'email': email,
            'country': 'BE',
            'language': 'en',
            'verification_token': verification_token,
            'token_generated_at': fields.Datetime.now() - timedelta(days=2),  # Expired token
        })
        
        # Check that is_token_expired is computed and stored
        self.assertIn('is_token_expired', pledge._fields)
        self.assertTrue(pledge._fields['is_token_expired'].compute)
        self.assertTrue(pledge._fields['is_token_expired'].store)
        
        # Verify is_token_expired value
        self.assertTrue(pledge.is_token_expired, "Token should be expired")
        
        # Update token_generated_at to a recent time
        pledge.write({
            'token_generated_at': fields.Datetime.now()
        })
        
        # Verify is_token_expired value is updated
        self.assertFalse(pledge.is_token_expired, "Token should not be expired")
        
    def test_manifest_version(self):
        """Test that the manifest version is updated to Odoo 17 format."""
        # Get the module
        module = self.env['ir.module.module'].search([('name', '=', 'egp_commons')], limit=1)
        
        # Check the version format
        self.assertTrue(module.latest_version.startswith('17.0'), 
                        f"Module version should start with 17.0, got {module.latest_version}")