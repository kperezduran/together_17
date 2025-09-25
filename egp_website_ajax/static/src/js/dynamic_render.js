/**
 * EGP Website AJAX - Dynamic Renderer
 * Observes DOM changes to dynamically mount OWL components when corresponding
 * data-owl-* markers are added after initial page load (e.g., via AJAX/snippets).
 */

/** @odoo-module **/

import { mount } from '@odoo/owl';
import { registry } from '@web/core/registry';

// Import components so we can mount them here
import { RegisterButton } from './register';
import { EventFlow } from './event_registration';
import {
    PortalApp,
    ProfileApp,
    PartnersWebsiteApp,
    DcApp,
    DcUploadApp,
    EventApp,
    GetInTouchApp,
    PartnerApp,
} from './apps_portal';

function mountIfNeeded(el, Cls, propsBuilder) {
    if (el.__owl_mounted__) {
        return;
    }
    const props = propsBuilder ? propsBuilder(el) : {};
    mount(Cls, { target: el, props });
    // mark as mounted to avoid duplicates
    el.__owl_mounted__ = true;
}

function scanAndMount(root = document) {
    // RegisterButton
    root.querySelectorAll('[data-owl-register]').forEach((el) =>
        mountIfNeeded(el, RegisterButton, (el) => ({
            param: el.dataset.param,
            label: el.dataset.label,
            successMessage: el.dataset.successMessage,
            failureMessage: el.dataset.failureMessage,
        }))
    );

    // Event registration flow
    root.querySelectorAll('[data-owl-event-registration]').forEach((el) =>
        mountIfNeeded(el, EventFlow, (el) => ({
            param: el.dataset.param,
            lang: el.dataset.lang,
        }))
    );

    // Portal and related apps
    root.querySelectorAll('[data-owl-portal]').forEach((el) =>
        mountIfNeeded(el, PortalApp, (el) => ({ section: el.dataset.section }))
    );
    root.querySelectorAll('[data-owl-profile]').forEach((el) =>
        mountIfNeeded(el, ProfileApp)
    );
    root.querySelectorAll('[data-owl-partners-website]').forEach((el) =>
        mountIfNeeded(el, PartnersWebsiteApp)
    );
    root.querySelectorAll('[data-owl-dc]').forEach((el) =>
        mountIfNeeded(el, DcApp)
    );
    root.querySelectorAll('[data-owl-dc-upload]').forEach((el) =>
        mountIfNeeded(el, DcUploadApp)
    );
    root.querySelectorAll('[data-owl-event]').forEach((el) =>
        mountIfNeeded(el, EventApp)
    );
    root.querySelectorAll('[data-owl-get-in-touch]').forEach((el) =>
        mountIfNeeded(el, GetInTouchApp)
    );
    root.querySelectorAll('[data-owl-partner]').forEach((el) =>
        mountIfNeeded(el, PartnerApp)
    );
}

function startDynamicRenderer() {
    // initial pass
    scanAndMount(document);

    // observe DOM mutations
    const observer = new MutationObserver((mutations) => {
        for (const m of mutations) {
            if (m.type === 'childList') {
                m.addedNodes.forEach((node) => {
                    if (node.nodeType === 1) {
                        // mount on the added node
                        scanAndMount(node);
                        // and also inside it
                        if (node.querySelector) {
                            scanAndMount(node);
                        }
                    }
                });
            }
        }
    });
    observer.observe(document.documentElement, { childList: true, subtree: true });
}

registry.category('services').add('egp_website_ajax.dynamic_renderer', {
    start() {
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', startDynamicRenderer, { once: true });
        } else {
            startDynamicRenderer();
        }
    },
});
