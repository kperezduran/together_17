/**
 * EGP Website AJAX - OWL Portal and related Apps (skeletons)
 * Minimal placeholders to progressively replace React apps with OWL.
 */

/** @odoo-module **/

import { Component, mount } from '@odoo/owl';
import { registry } from '@web/core/registry';

export class PortalApp extends Component {
    static template = 'egp_website_ajax.PortalApp';
    static props = { section: { type: String, optional: true } };
}

export class ProfileApp extends Component {
    static template = 'egp_website_ajax.ProfileApp';
}

export class PartnersWebsiteApp extends Component {
    static template = 'egp_website_ajax.PartnersWebsiteApp';
}

export class DcApp extends Component {
    static template = 'egp_website_ajax.DcApp';
}

export class DcUploadApp extends Component {
    static template = 'egp_website_ajax.DcUploadApp';
}

export class EventApp extends Component {
    static template = 'egp_website_ajax.EventApp';
}

export class GetInTouchApp extends Component {
    static template = 'egp_website_ajax.GetInTouchApp';
}

export class PartnerApp extends Component {
    static template = 'egp_website_ajax.PartnerApp';
}

function mountBySelector(Cls, selector, propsBuilder) {
    const els = document.querySelectorAll(selector);
    for (const el of els) {
        const props = propsBuilder ? propsBuilder(el) : {};
        mount(Cls, { target: el, props });
    }
}

function startup() {
    mountBySelector(PortalApp, '[data-owl-portal]', (el) => ({ section: el.dataset.section }));
    mountBySelector(ProfileApp, '[data-owl-profile]');
    mountBySelector(PartnersWebsiteApp, '[data-owl-partners-website]');
    mountBySelector(DcApp, '[data-owl-dc]');
    mountBySelector(DcUploadApp, '[data-owl-dc-upload]');
    mountBySelector(EventApp, '[data-owl-event]');
    mountBySelector(GetInTouchApp, '[data-owl-get-in-touch]');
    mountBySelector(PartnerApp, '[data-owl-partner]');
}

registry.category('services').add('egp_website_ajax.apps_start', {
    start() {
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', startup);
        } else {
            startup();
        }
    },
});
