# -*- coding: utf-8 -*-

import logging
from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)

def migrate(cr, version):
    """
    This function is called after the module is updated to version 17.0.1.0.0.
    It performs post-migration tasks to ensure data consistency.
    """
    _logger.info("Starting post-migration script for egp_commons module to version %s", version)
    
    # Get environment with superuser
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # Recompute stored computed fields that were updated during migration
    _logger.info("Recomputing stored computed fields...")
    
    # Recompute is_token_expired in egp.pledge.vote
    pledge_votes = env['egp.pledge.vote'].search([])
    if pledge_votes:
        _logger.info("Recomputing is_token_expired for %d pledge votes", len(pledge_votes))
        for pledge in pledge_votes:
            pledge._check_token_expiry()
    
    _logger.info("Post-migration script for egp_commons module completed successfully")