odoo.define('egp_debug.download_center', function (require) {
    'use strict';

    var Dialog = require('web.Dialog');
    var publicWidget = require('web.public.widget');

    const agreeCheckV2 = $('#download-centre_agree_v2');
    const dLinkV2 = $('#download-centre_download-btn_v2');
    const allMaterials = $('#allMaterials');
    const items = $('.dc_item');

    var urlV2 = '#'
    publicWidget.registry.downloadCenterPage = publicWidget.Widget.extend({
        selector: '.js_content_page',
        events: {
            'change .language_select_downloadCenter': '_onChangeLanguage',
            'click button.language_item': '_onClickDeleteTag',
        },

        checkConditions: function () {
            let ids = [];
            // Corrected query for checked items
            var items_checked = document.querySelectorAll('.dc_item:checked');
            var agree_check = document.querySelector('#download-centre_agree_v2');
            var dLink = document.querySelector('#download-centre_download-btn_v2');

            var urlV2 = '#';
            if (agree_check.checked && items_checked.length > 0) {

                if (dLink.classList.contains('disabled')) {
                    dLink.classList.remove('disabled');
                }

                // Iterate through checked items and gather tokens
                items_checked.forEach(function (item) {
                    console.log(item);
                    var parent_container = item.parentElement;


                    if (parent_container) {
                        console.log(parent_container);
                        // Find all '.language_item.show' within this parent container
                        parent_container.querySelectorAll('.language_item.show').forEach(function (languageItem) {
                            console.log(languageItem);

                                ids.push(languageItem.dataset.token); // Collect the data-token attribute
                        });
                    }

                    // Push document IDs from checked items
                    ids.push(item.id.replace('doc_', ''));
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


        // _updateDownload(token) {
        //     const downloadBtn = document.querySelector('#download-center_download-btn_v2');
        //     if (downloadBtn) {
        //         // Add the token to the href attribute if it does not already exist
        //         if (!downloadBtn.href.includes(token)) {
        //             downloadBtn.href += ',' + token;
        //         }
        //     }
        // },
        //
        // _removeDownload(token) {
        //     const downloadBtn = document.querySelector('#download-center_download-btn_v2');
        //     if (downloadBtn) {
        //         // Remove the token from the href attribute if it exists
        //         const tokenPattern = ',' + token;
        //         if (downloadBtn.href.includes(tokenPattern)) {
        //             downloadBtn.href = downloadBtn.href.replace(tokenPattern, '');
        //         }
        //     }
        // },
        _onChangeLanguage: function (ev) {
            var elem = ev.target;
            var language_id = elem.value;
            var container = elem.parentElement;
            var languageToShow = container.querySelector('.language_item[data-languageid="doc_' + language_id + '"]');
            // var token = languageToShow.dataset.token;
            // this._updateDownload(token);
            var optionID = '#doc_' + language_id;
            var optionToHide = elem.querySelector(optionID);

            if (languageToShow && optionToHide) {
                languageToShow.removeAttribute("hidden");
                languageToShow.classList.add('show');
                optionToHide.setAttribute("hidden", "true");
            }
            var countOptions = elem.querySelectorAll('option.language_select_option').length;
            var items = container.querySelectorAll('.language_item.show');
            if ((countOptions == items.length) && !elem.getAttribute('hidden')) {
                elem.setAttribute("hidden", "true");
            } else if ((countOptions != items.length) && elem.getAttribute('hidden')) {
                elem.removeAttribute("hidden");

            }
            elem.value = '';

            this.checkConditions();
        },
        _onClickDeleteTag: function (ev) {

            ev.preventDefault();
            var parent = ev.target;

            // var parent = elem.parentElement;
            var container = parent.parentElement.parentElement;
            var language_id = parent.dataset.languageid;
            var optionID = '#' + language_id;
            var optionToHide = container.querySelector(optionID);
            // var token = parent.dataset.token;
            // this._removeDownload(token);
            if (parent && optionToHide) {
                // parent.classList.add('hidden');
                // parent.classList.remove('show');
                // optionToHide.classList.remove('hidden');
                parent.setAttribute("hidden", "true");
                parent.classList.remove('show');
                optionToHide.removeAttribute("hidden");
            }

            var countOptions = container.querySelectorAll('option.language_select_option').length;
            var items = container.querySelectorAll('.language_item.show');
            var select = container.querySelector('.language_select_downloadCenter');

            if ((countOptions == items.length) && !select.getAttribute('hidden')) {
                select.setAttribute("hidden", "true");
            } else if ((countOptions != items.length) && select.getAttribute('hidden')) {
                select.removeAttribute("hidden");

            }

            this.checkConditions();
        },
    })
});

