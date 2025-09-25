/**
 * EGP Website AJAX - OWL Event Registration Flow
 * Minimal OWL port of spa_vite/src/event_registration/Event.jsx
 * It orchestrates registration screens and reuses RegisterButton.
 */

/** @odoo-module **/

import { Component, onMounted, useState, mount } from '@odoo/owl';
import { registry } from '@web/core/registry';
import { useService } from '@web/core/utils/hooks';
import { RegisterButton } from './register';

function computeIsConnected(sessionInfo) {
    const uid = Number(sessionInfo?.uid ?? sessionInfo?.user_id) || 0;
    return !!uid && sessionInfo?.is_public === false;
}

export class EventFlow extends Component {
    static template = 'egp_website_ajax.EventFlow';
    static props = {
        param: { type: String, optional: true },
        lang: { type: String, optional: true },
    };

    setup() {
        const si = window.odoo?.__session_info__ ?? null;
        const initialConnected = computeIsConnected(si);
        const param = this.props.param || 'event';
        this.state = useState({
            screen: param === 'volunteer' ? 'volunteer_register' : (initialConnected ? 'event_register' : 'website_register'),
            connected: initialConnected,
            regions: [],
            loadingRegions: true,
            error: '',
        });
        this.rpc = useService('rpc');
        onMounted(async () => {
            try {
                const lang = this.props.lang || (window.lang || 'en');
                const prefix = lang && lang !== 'en' ? `/${lang}` : '/en_GB';
                const data = await this._httpGet(`${prefix}/api/regions`);
                this.state.regions = Array.isArray(data) ? data : [];
            } catch (e) {
                this.state.error = e?.message || 'Failed to load regions';
            } finally {
                this.state.loadingRegions = false;
            }
        });
    }

    async _httpGet(route) {
        // rpc service can call controllers; for GET use fetch to avoid payload
        const resp = await fetch(route, { credentials: 'same-origin' });
        if (!resp.ok) {
            throw new Error(`HTTP ${resp.status}`);
        }
        return await resp.json();
    }

    goTo(screen) {
        this.state.screen = screen;
    }

    onAfterLogin() {
        const si = window.odoo?.__session_info__ ?? null;
        this.state.connected = computeIsConnected(si);
        if (this.props.param === 'volunteer') {
            this.goTo('volunteer_register');
        }
    }
}

// Auto-mount for elements with data-owl-event-registration attribute
function mountAllEventFlows(env) {
    const els = document.querySelectorAll('[data-owl-event-registration]');
    for (const el of els) {
        const props = {
            param: el.dataset.param,
            lang: el.dataset.lang,
        };
        mount(EventFlow, { target: el, props });
    }
}

// Startup registry to mount on DOM ready
registry.category('services').add('egp_website_ajax.event_registration_start', {
    start(env) {
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', () => mountAllEventFlows(env));
        } else {
            mountAllEventFlows(env);
        }
    },
});
