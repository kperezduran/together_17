/**
 * EGP Website AJAX - OWL Register Button
 * Minimal OWL port of spa_vite/src/event_registration/RegisterButton.jsx
 * It posts to `/api/profile/events/register/${param}` and shows success/error.
 */

/** @odoo-module **/

import { Component, useState, onMounted, mount } from '@odoo/owl';
import { useService } from '@web/core/utils/hooks';
import { registry } from '@web/core/registry';

export class RegisterButton extends Component {
    static template = 'egp_website_ajax.RegisterButton';
    static props = {
        param: { type: String, optional: true },
        label: { type: String, optional: true },
        successMessage: { type: String, optional: true },
        failureMessage: { type: String, optional: true },
    };

    setup() {
        this.state = useState({ loading: false, done: false, error: '' });
        this.rpc = useService('rpc');
        onMounted(() => {
            // no-op; placeholder for future hydration if needed
        });
    }

    async onClick() {
        if (this.state.loading || this.state.done) return;
        this.state.loading = true;
        this.state.error = '';
        try {
            // The React code posts to /api/profile/events/register/${param}
            const param = this.props.param || 'event';
            const route = `/api/profile/events/register/${param}`;
            // rpc service supports calling HTTP routes; we pass csrf_token implicitly via headers
            const result = await this.rpc(route, { csrf_token: odoo.csrf_token });
            if (result && (result.ok || result.success || result.registered)) {
                this.state.done = true;
                // Notify outer context (if any) that registration completed
                if (this.el) {
                    this.el.dispatchEvent(new CustomEvent('egp-register-done', { bubbles: true, detail: result }));
                }
            } else {
                const msg = this.props.failureMessage || (result && (result.error || result.message)) || 'Registration failed';
                this.state.error = msg;
            }
        } catch (err) {
            this.state.error = (err && err.message) || this.props.failureMessage || 'Registration failed';
        } finally {
            this.state.loading = false;
        }
    }
}

// Auto-mount for elements with data-owl-register attribute
function mountAllRegisterButtons(env) {
    const els = document.querySelectorAll('[data-owl-register]');
    for (const el of els) {
        const props = {
            param: el.dataset.param,
            label: el.dataset.label,
            successMessage: el.dataset.successMessage,
            failureMessage: el.dataset.failureMessage,
        };
        // Mount component on element using OWL helper
        mount(RegisterButton, { target: el, props });
    }
}

// Register a startup hook so it runs on frontend load
registry.category('services').add('egp_website_ajax.register_start', {
    start(env) {
        // Defer to ensure DOM ready
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', () => mountAllRegisterButtons(env));
        } else {
            mountAllRegisterButtons(env);
        }
    },
});
