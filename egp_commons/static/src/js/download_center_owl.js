/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";

/**
 * Widget for the download center page functionality
 * Migrated to Odoo 17 compatibility
 */
publicWidget.registry.downloadCenterPage = publicWidget.Widget.extend({
    selector: '.js_content_page',
    events: {
        'change .language_select_downloadCenter': '_onChangeLanguage',
        'click button.language_item': '_onClickDeleteTag',
    },

    /**
     * Check conditions for enabling/disabling download button
     * and build the download URL based on selected items
     */
    checkConditions: function () {
        let ids = [];
        // Query for checked items
        var items_checked = document.querySelectorAll('.dc_item:checked') || [];
        var agree_check = document.querySelector('#download-centre_agree_v2');
        var dLink = document.querySelector('#download-centre_download-btn_v2');

        // If required elements don't exist, exit early
        if (!agree_check || !dLink) {
            console.log('Download center elements not found');
            return;
        }

        var urlV2 = '#';
        if (agree_check.checked && items_checked.length > 0) {
            if (dLink.classList.contains('disabled')) {
                dLink.classList.remove('disabled');
            }

            // Iterate through checked items and gather tokens
            items_checked.forEach(function (item) {
                var parent_container = item.parentElement;

                if (parent_container) {
                    // Find all '.language_item.show' within this parent container
                    var languageItems = parent_container.querySelectorAll('.language_item.show') || [];
                    languageItems.forEach(function (languageItem) {
                        if (languageItem && languageItem.dataset && languageItem.dataset.token) {
                            ids.push(languageItem.dataset.token); // Collect the data-token attribute
                        }
                    });
                }

                // Push document IDs from checked items
                if (item && item.id) {
                    ids.push(item.id.replace('doc_', ''));
                }
            });

            // Build the download URL
            urlV2 = '/download-center/download/?items=' + ids.join(',');
        } else {
            dLink.classList.add('disabled');
            urlV2 = '#';
        }

        // Set the href attribute for the download link
        dLink.href = urlV2;
    },

    /**
     * Handle language selection change
     * @param {Event} ev - Change event
     */
    _onChangeLanguage: function (ev) {
        if (!ev || !ev.target) {
            console.log('Change event or target not found');
            return;
        }

        var elem = ev.target;
        var language_id = elem.value;
        var container = elem.parentElement;

        if (!container) {
            console.log('Container element not found');
            return;
        }

        var languageToShow = container.querySelector('.language_item[data-languageid="doc_' + language_id + '"]');
        var optionID = '#doc_' + language_id;
        var optionToHide = elem.querySelector(optionID);

        if (languageToShow && optionToHide) {
            languageToShow.removeAttribute("hidden");
            languageToShow.classList.add('show');
            optionToHide.setAttribute("hidden", "true");
        }

        var countOptions = elem.querySelectorAll('option.language_select_option').length || 0;
        var items = container.querySelectorAll('.language_item.show') || [];
        
        if ((countOptions == items.length) && !elem.getAttribute('hidden')) {
            elem.setAttribute("hidden", "true");
        } else if ((countOptions != items.length) && elem.getAttribute('hidden')) {
            elem.removeAttribute("hidden");
        }
        
        elem.value = '';

        this.checkConditions();
    },

    /**
     * Handle click on delete tag button
     * @param {Event} ev - Click event
     */
    _onClickDeleteTag: function (ev) {
        if (!ev || !ev.target) {
            console.log('Click event or target not found');
            return;
        }

        ev.preventDefault();
        var parent = ev.target;
        
        if (!parent.parentElement || !parent.parentElement.parentElement) {
            console.log('Parent container elements not found');
            return;
        }
        
        var container = parent.parentElement.parentElement;
        
        if (!parent.dataset || !parent.dataset.languageid) {
            console.log('Language ID not found');
            return;
        }
        
        var language_id = parent.dataset.languageid;
        var optionID = '#' + language_id;
        var optionToHide = container.querySelector(optionID);

        if (parent && optionToHide) {
            parent.setAttribute("hidden", "true");
            parent.classList.remove('show');
            optionToHide.removeAttribute("hidden");
        }

        var countOptions = container.querySelectorAll('option.language_select_option').length || 0;
        var items = container.querySelectorAll('.language_item.show') || [];
        var select = container.querySelector('.language_select_downloadCenter');

        if (select) {
            if ((countOptions == items.length) && !select.getAttribute('hidden')) {
                select.setAttribute("hidden", "true");
            } else if ((countOptions != items.length) && select.getAttribute('hidden')) {
                select.removeAttribute("hidden");
            }
        }

        this.checkConditions();
    },
});