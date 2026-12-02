/* =====================================================================
   Vishakha AI · Onboarding UI behaviour
   Progressive enhancement only: every form still posts normally to the
   same Django views if this file fails to load.
   ===================================================================== */
(function () {
    "use strict";

    var doc = document;
    var root = doc.documentElement;
    root.classList.remove("ob-no-js");

    /* ------------------------------------------------------------------
       Icons
       ------------------------------------------------------------------ */
    function svg(paths) {
        return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
            'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" ' +
            'aria-hidden="true">' + paths + "</svg>";
    }

    var ASSET_ICONS = {
        laptop: '<rect x="4" y="4" width="16" height="11" rx="2"/><path d="M2 19h20"/>',
        desktop: '<rect x="3" y="3" width="18" height="13" rx="2"/><path d="M8 21h8M12 16v5"/>',
        monitor: '<rect x="2" y="4" width="20" height="12" rx="2"/><path d="M9 20h6M12 16v4"/>',
        keyboard_mouse: '<rect x="2" y="6" width="14" height="11" rx="2"/><path d="M5 9.5h.01M8 9.5h.01M11 9.5h.01M5 13.5h7"/><rect x="18" y="8" width="4" height="8" rx="2"/>',
        headset: '<path d="M3 15v-3a9 9 0 0 1 18 0v3"/><rect x="2" y="14" width="5" height="7" rx="2"/><rect x="17" y="14" width="5" height="7" rx="2"/>',
        mobile: '<rect x="6" y="2" width="12" height="20" rx="3"/><path d="M11 18h2"/>',
        sim: '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><rect x="8" y="11" width="8" height="7" rx="1"/>',
        tablet: '<rect x="4" y="2" width="16" height="20" rx="2"/><path d="M12 18h.01"/>',
        email: '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-10 6L2 7"/>',
        sap: '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 1.7 4 3 9 3s9-1.3 9-3V5M3 12c0 1.7 4 3 9 3s9-1.3 9-3"/>',
        peoplestrong: '<circle cx="9" cy="7" r="4"/><path d="M2 21v-1a6 6 0 0 1 12 0v1M16 3.1a4 4 0 0 1 0 7.8M22 21v-1a6 6 0 0 0-4-5.6"/>',
        software: '<path d="m16 18 6-6-6-6M8 6l-6 6 6 6"/>',
        access_card: '<rect x="2" y="5" width="20" height="14" rx="2"/><circle cx="8" cy="12" r="2"/><path d="M14 10h4M14 14h4"/>',
        safety_shoes: '<path d="M3 17V7h6l1 4 7 2c2.5.7 4 2 4 4v1H3z"/><path d="M3 21h18"/>',
        helmet: '<path d="M2 18h20M4 18v-3a8 8 0 0 1 16 0v3"/><path d="M10 7V5h4v2"/>',
        safety_glasses: '<circle cx="6" cy="14" r="4"/><circle cx="18" cy="14" r="4"/><path d="M10 14h4M2 14l1-6M22 14l-1-6"/>',
        uniform: '<path d="M8 3 4 6l2 4 2-1v12h8V9l2 1 2-4-4-3c0 2-1.8 3-4 3S8 5 8 3z"/>',
        other_ppe: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>',
        desk_chair: '<path d="M7 3h10v8H7zM5 11h14M8 11v4h8v-4M12 15v4M7 21l5-2 5 2"/>',
        tools: '<path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.5 2.5-2.4-.6-.6-2.4z"/>',
        other: '<path d="M21 8 12 3 3 8v8l9 5 9-5z"/><path d="m3 8 9 5 9-5M12 13v8"/>'
    };

    var ASSET_META = {
        laptop: ["Laptop", "it"],
        desktop: ["Desktop Computer", "it"],
        monitor: ["Monitor", "it"],
        keyboard_mouse: ["Keyboard and Mouse", "it"],
        headset: ["Headset", "it"],
        mobile: ["Mobile Phone", "it"],
        sim: ["SIM Card", "it"],
        tablet: ["Tablet", "it"],
        email: ["Email Account", "access"],
        sap: ["ERP / SAP Access", "access"],
        peoplestrong: ["PeopleStrong Access", "access"],
        software: ["Software / Licences", "access"],
        access_card: ["Access Card", "access"],
        safety_shoes: ["Safety Shoes", "safety"],
        helmet: ["Safety Helmet", "safety"],
        safety_glasses: ["Safety Glasses", "safety"],
        uniform: ["Uniform", "safety"],
        other_ppe: ["Other PPE / Safety Kit", "safety"],
        desk_chair: ["Office Desk and Chair", "workplace"],
        tools: ["Job-Specific Tools", "workplace"],
        other: ["Other Asset", "workplace"]
    };

    var GROUP_LABELS = {
        it: "IT Hardware",
        access: "Accounts & Access",
        safety: "Safety & PPE",
        workplace: "Workplace"
    };

    var UI_ICONS = {
        info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>',
        success: '<circle cx="12" cy="12" r="10"/><path d="m8 12 3 3 5-6"/>',
        warning: '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4M12 17h.01"/>',
        error: '<circle cx="12" cy="12" r="10"/><path d="m15 9-6 6M9 9l6 6"/>',
        close: '<path d="M18 6 6 18M6 6l12 12"/>',
        question: '<circle cx="12" cy="12" r="10"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3M12 17h.01"/>'
    };

    function assetIcon(key) {
        return svg(ASSET_ICONS[key] || ASSET_ICONS.other);
    }

    function applyAssetDecorations(scope) {
        (scope || doc).querySelectorAll("[data-icon]").forEach(function (el) {
            if (!el.dataset.iconDone) {
                el.innerHTML = assetIcon(el.dataset.icon);
                el.dataset.iconDone = "1";
            }
        });

        (scope || doc).querySelectorAll("[data-asset-label]").forEach(function (el) {
            var meta = ASSET_META[el.dataset.assetLabel];
            if (meta) { el.textContent = meta[0]; }
        });

        (scope || doc).querySelectorAll("[data-asset-group]").forEach(function (el) {
            var meta = ASSET_META[el.dataset.assetGroup];
            el.textContent = meta ? GROUP_LABELS[meta[1]] : "Other";
        });
    }

    /* ------------------------------------------------------------------
       Small helpers
       ------------------------------------------------------------------ */
    var reduceMotion = window.matchMedia &&
        window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    function jelly(el) {
        if (!el || reduceMotion) { return; }
        el.classList.remove("ob-jelly-anim");
        void el.offsetWidth;
        el.classList.add("ob-jelly-anim");
    }

    doc.addEventListener("animationend", function (e) {
        if (e.animationName === "ob-jelly") {
            e.target.classList.remove("ob-jelly-anim");
        }
    });

    function hashHue(text) {
        var h = 0;
        for (var i = 0; i < text.length; i++) {
            h = (h * 31 + text.charCodeAt(i)) % 360;
        }
        return h;
    }

    function initials(name) {
        var parts = String(name || "").trim().split(/[\s._@-]+/).filter(Boolean);
        if (!parts.length) { return "?"; }
        if (parts.length === 1) { return parts[0].slice(0, 2).toUpperCase(); }
        return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
    }

    /* ------------------------------------------------------------------
       Toasts (Django messages + client-side)
       ------------------------------------------------------------------ */
    function toastType(tags) {
        tags = tags || "";
        if (tags.indexOf("error") > -1) { return "error"; }
        if (tags.indexOf("warning") > -1) { return "warning"; }
        if (tags.indexOf("success") > -1) { return "success"; }
        return "info";
    }

    function dismissToast(el) {
        if (!el || el.classList.contains("is-leaving")) { return; }
        el.classList.add("is-leaving");
        setTimeout(function () { el.remove(); }, 360);
    }

    function decorateToast(el) {
        var type = toastType(el.dataset.tags);
        el.classList.add("ob-toast--" + type);
        el.setAttribute("role", type === "error" ? "alert" : "status");

        var icon = doc.createElement("span");
        icon.className = "ob-toast__icon";
        icon.innerHTML = svg(UI_ICONS[type]);
        el.prepend(icon);

        var close = doc.createElement("button");
        close.type = "button";
        close.className = "ob-toast__close";
        close.setAttribute("aria-label", "Dismiss");
        close.innerHTML = svg(UI_ICONS.close);
        close.addEventListener("click", function () { dismissToast(el); });
        el.appendChild(close);

        var ttl = type === "error" ? 12000 : type === "warning" ? 9000 : 6000;
        var timer = setTimeout(function () { dismissToast(el); }, ttl);
        el.addEventListener("mouseenter", function () { clearTimeout(timer); });
    }

    function toast(message, tags) {
        var stack = doc.querySelector(".ob-toasts");
        if (!stack) {
            stack = doc.createElement("div");
            stack.className = "ob-toasts";
            doc.body.appendChild(stack);
        }
        var el = doc.createElement("div");
        el.className = "ob-toast";
        el.dataset.tags = tags || "info";
        var msg = doc.createElement("div");
        msg.className = "ob-toast__msg";
        msg.textContent = message;
        el.appendChild(msg);
        stack.appendChild(el);
        decorateToast(el);
    }

    window.obToast = toast;

    /* ------------------------------------------------------------------
       Confirm modal (replaces window.confirm)
       ------------------------------------------------------------------ */
    function confirmDialog(opts) {
        return new Promise(function (resolve) {
            var lastFocus = doc.activeElement;
            var wrap = doc.createElement("div");
            wrap.className = "ob-modal";
            wrap.setAttribute("role", "dialog");
            wrap.setAttribute("aria-modal", "true");
            wrap.innerHTML =
                '<div class="ob-modal__box">' +
                '<div class="ob-modal__icon">' + svg(UI_ICONS.question) + "</div>" +
                "<h3></h3><p></p>" +
                '<div class="ob-modal__actions">' +
                '<button type="button" class="ob-btn ob-btn--ghost" data-act="no">Go back</button>' +
                '<button type="button" class="ob-btn" data-act="yes"></button>' +
                "</div></div>";
            wrap.querySelector("h3").textContent = opts.title || "Are you sure?";
            wrap.querySelector("p").textContent = opts.text || "";
            var yes = wrap.querySelector('[data-act="yes"]');
            yes.textContent = opts.ok || "Confirm";
            if (opts.variant) { yes.classList.add("ob-btn--" + opts.variant); }
            doc.body.appendChild(wrap);
            yes.focus();

            function close(result) {
                doc.removeEventListener("keydown", onKey);
                wrap.classList.add("is-leaving");
                setTimeout(function () {
                    wrap.remove();
                    if (lastFocus && lastFocus.focus) { lastFocus.focus(); }
                }, 200);
                resolve(result);
            }

            function onKey(e) {
                if (e.key === "Escape") { close(false); }
                if (e.key === "Tab") {
                    var no = wrap.querySelector('[data-act="no"]');
                    e.preventDefault();
                    (doc.activeElement === yes ? no : yes).focus();
                }
            }

            doc.addEventListener("keydown", onKey);
            wrap.addEventListener("click", function (e) {
                if (e.target === wrap) { close(false); }
                var act = e.target.closest("[data-act]");
                if (act) { close(act.dataset.act === "yes"); }
            });
        });
    }

    /* ------------------------------------------------------------------
       Forms: confirm, loading state, double-submit guard
       ------------------------------------------------------------------ */
    function setLoading(btn, on) {
        if (!btn) { return; }
        if (on) {
            if (btn.classList.contains("is-loading")) { return; }
            btn.classList.add("is-loading");
            var sp = doc.createElement("span");
            sp.className = "ob-spinner";
            btn.prepend(sp);
            if (btn.dataset.loadingText) {
                btn.dataset.originalHtml = btn.innerHTML;
                var label = btn.querySelector(".ob-btn__label");
                if (label) { label.textContent = btn.dataset.loadingText; }
            }
        } else {
            btn.classList.remove("is-loading");
            var s = btn.querySelector(".ob-spinner");
            if (s) { s.remove(); }
        }
    }

    doc.addEventListener("submit", function (e) {
        var form = e.target;
        if (!(form instanceof HTMLFormElement)) { return; }

        var submitter = e.submitter ||
            form.querySelector('button[type="submit"], button:not([type])');

        if (form.dataset.submitting === "1") {
            e.preventDefault();
            return;
        }

        // Optional custom validation hook (e.g. asset picker)
        if (form.dataset.validate === "assets") {
            var count = form.querySelectorAll('input[name="selected_assets"]:checked').length;
            if (!count) {
                e.preventDefault();
                toast("Please select at least one asset before submitting.", "error");
                jelly(form.querySelector(".ob-asset-grid"));
                return;
            }
        }

        if (form.dataset.confirm && form.dataset.confirmed !== "1") {
            e.preventDefault();
            confirmDialog({
                title: form.dataset.confirmTitle,
                text: form.dataset.confirm,
                ok: form.dataset.confirmOk,
                variant: form.dataset.confirmVariant
            }).then(function (ok) {
                if (!ok) { return; }
                form.dataset.confirmed = "1";
                if (form.requestSubmit) {
                    form.requestSubmit(submitter && submitter.form === form ? submitter : undefined);
                } else {
                    form.submit();
                }
            });
            return;
        }

        form.dataset.submitting = "1";
        setLoading(submitter, true);
    });

    // Reset buttons when the browser restores the page from cache (Back)
    window.addEventListener("pageshow", function (e) {
        if (!e.persisted) { return; }
        doc.querySelectorAll("form").forEach(function (f) {
            delete f.dataset.submitting;
            delete f.dataset.confirmed;
        });
        doc.querySelectorAll(".ob-btn.is-loading").forEach(function (b) { setLoading(b, false); });
    });

    /* ------------------------------------------------------------------
       Collapse panels
       ------------------------------------------------------------------ */
    function initCollapse() {
        doc.querySelectorAll("[data-collapse-toggle]").forEach(function (btn) {
            var target = doc.getElementById(btn.dataset.collapseToggle);
            if (!target) { return; }
            btn.addEventListener("click", function () {
                var open = !target.classList.contains("is-open");
                target.classList.toggle("is-open", open);
                doc.querySelectorAll('[data-collapse-toggle="' + target.id + '"]').forEach(function (b) {
                    b.setAttribute("aria-expanded", open ? "true" : "false");
                });
                jelly(btn);
                if (open) {
                    var first = target.querySelector("input, select, textarea");
                    if (first) { setTimeout(function () { first.focus({ preventScroll: true }); }, 250); }
                    setTimeout(function () {
                        target.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "nearest" });
                    }, 200);
                }
            });
        });
    }

    /* ------------------------------------------------------------------
       Searchable / filterable lists
       ------------------------------------------------------------------ */
    function initLists() {
        doc.querySelectorAll("[data-list]").forEach(function (list) {
            var scope = list.closest("[data-list-scope]") || doc;
            var items = Array.prototype.slice.call(list.querySelectorAll("[data-item]"));
            var search = scope.querySelector("[data-list-search]");
            var chips = scope.querySelectorAll("[data-list-filter]");
            var empty = scope.querySelector("[data-list-empty]");
            var state = { q: "", filter: "all" };

            // counts per state
            var counts = { all: items.length };
            items.forEach(function (it) {
                (it.dataset.state || "").split(" ").forEach(function (s) {
                    if (s) { counts[s] = (counts[s] || 0) + 1; }
                });
            });
            doc.querySelectorAll("[data-count-for]").forEach(function (el) {
                var n = counts[el.dataset.countFor] || 0;
                el.textContent = n;
                el.dataset.count = n;
            });

            function apply() {
                var visible = 0;
                items.forEach(function (it) {
                    var text = (it.dataset.search || it.textContent || "").toLowerCase();
                    var states = (it.dataset.state || "").split(" ");
                    var ok = (!state.q || text.indexOf(state.q) > -1) &&
                        (state.filter === "all" || states.indexOf(state.filter) > -1);
                    it.hidden = !ok;
                    if (ok) { visible++; }
                });
                if (empty) { empty.hidden = visible > 0 || !items.length; }
            }

            if (search) {
                search.addEventListener("input", function () {
                    state.q = this.value.trim().toLowerCase();
                    apply();
                });
            }

            chips.forEach(function (chip) {
                chip.addEventListener("click", function () {
                    chips.forEach(function (c) {
                        c.classList.toggle("is-active", c === chip);
                        c.setAttribute("aria-pressed", c === chip ? "true" : "false");
                    });
                    state.filter = chip.dataset.listFilter;
                    jelly(chip);
                    apply();
                });
            });
        });
    }

    /* ------------------------------------------------------------------
       Asset picker (manager)
       ------------------------------------------------------------------ */
    function initAssetPicker() {
        doc.querySelectorAll("[data-asset-picker]").forEach(function (picker) {
            var tiles = Array.prototype.slice.call(picker.querySelectorAll(".ob-asset"));
            var inputs = tiles.map(function (t) { return t.querySelector("input"); }).filter(Boolean);
            var countEls = doc.querySelectorAll("[data-selected-count]");
            var textEls = doc.querySelectorAll("[data-selected-text]");
            var chips = picker.querySelectorAll("[data-group-filter]");
            var search = picker.querySelector("[data-asset-search]");
            var empty = picker.querySelector("[data-asset-empty]");
            var filter = { group: "all", q: "" };

            tiles.forEach(function (t) {
                var meta = ASSET_META[t.dataset.asset];
                t.dataset.group = meta ? meta[1] : "workplace";
            });

            function update(bounce) {
                var selected = inputs.filter(function (i) { return i.checked; });
                tiles.forEach(function (t) {
                    var i = t.querySelector("input");
                    t.classList.toggle("is-checked", !!(i && i.checked));
                });
                countEls.forEach(function (el) {
                    el.textContent = selected.length;
                    if (bounce) { jelly(el); }
                });
                var names = selected.map(function (i) {
                    var tile = i.closest(".ob-asset");
                    var n = tile && tile.querySelector(".ob-asset__name");
                    return n ? n.textContent.trim() : i.value;
                });
                textEls.forEach(function (el) {
                    el.textContent = names.length
                        ? names.slice(0, 3).join(", ") + (names.length > 3 ? " +" + (names.length - 3) + " more" : "")
                        : "Nothing selected yet";
                });
            }

            function applyFilter() {
                var shown = 0;
                tiles.forEach(function (t) {
                    var name = (t.textContent || "").toLowerCase();
                    var ok = (filter.group === "all" || t.dataset.group === filter.group ||
                        (filter.group === "recommended" && t.dataset.recommended === "1") ||
                        (filter.group === "selected" && t.classList.contains("is-checked"))) &&
                        (!filter.q || name.indexOf(filter.q) > -1);
                    t.hidden = !ok;
                    if (ok) { shown++; }
                });
                if (empty) { empty.hidden = shown > 0; }
            }

            inputs.forEach(function (i) {
                i.addEventListener("change", function () {
                    jelly(i.closest(".ob-asset"));
                    update(true);
                });
            });

            chips.forEach(function (chip) {
                chip.addEventListener("click", function () {
                    chips.forEach(function (c) {
                        c.classList.toggle("is-active", c === chip);
                        c.setAttribute("aria-pressed", c === chip ? "true" : "false");
                    });
                    filter.group = chip.dataset.groupFilter;
                    jelly(chip);
                    applyFilter();
                });
            });

            if (search) {
                search.addEventListener("input", function () {
                    filter.q = this.value.trim().toLowerCase();
                    applyFilter();
                });
            }

            picker.querySelectorAll("[data-pick]").forEach(function (btn) {
                btn.addEventListener("click", function () {
                    var mode = btn.dataset.pick;
                    inputs.forEach(function (i) {
                        var tile = i.closest(".ob-asset");
                        if (mode === "none") { i.checked = false; }
                        if (mode === "recommended") { i.checked = tile.dataset.recommended === "1"; }
                    });
                    tiles.forEach(function (t, idx) {
                        if (!t.hidden) { setTimeout(function () { jelly(t); }, idx * 18); }
                    });
                    jelly(btn);
                    update(true);
                    applyFilter();
                });
            });

            update(false);
        });
    }

    /* ------------------------------------------------------------------
       Count-up numbers, progress bars, avatars
       ------------------------------------------------------------------ */
    function countUp(el) {
        var target = parseInt(el.dataset.count, 10) || 0;
        if (reduceMotion || target === 0) { el.textContent = target; return; }
        var start = null;
        var dur = 900 + Math.min(target, 50) * 12;
        function frame(ts) {
            if (!start) { start = ts; }
            var p = Math.min((ts - start) / dur, 1);
            var eased = 1 - Math.pow(1 - p, 4);
            el.textContent = Math.round(target * eased);
            if (p < 1) { requestAnimationFrame(frame); } else { jelly(el); }
        }
        el.textContent = "0";
        requestAnimationFrame(frame);
    }

    function initNumbers() {
        doc.querySelectorAll("[data-count]").forEach(countUp);

        doc.querySelectorAll("[data-progress]").forEach(function (el) {
            var p = Math.max(0, Math.min(100, parseFloat(el.dataset.progress) || 0));
            setTimeout(function () {
                if (el.classList.contains("ob-ring")) {
                    var cur = 0;
                    var step = function () {
                        cur = Math.min(p, cur + Math.max(1, p / 40));
                        el.style.setProperty("--p", cur);
                        if (cur < p) { requestAnimationFrame(step); }
                    };
                    reduceMotion ? el.style.setProperty("--p", p) : requestAnimationFrame(step);
                } else {
                    var bar = el.querySelector("span");
                    if (bar) { bar.style.width = p + "%"; }
                }
            }, 250);
        });

        doc.querySelectorAll("[data-avatar]").forEach(function (el) {
            var name = el.dataset.avatar || "";
            if (!el.textContent.trim()) { el.textContent = initials(name); }
            el.style.setProperty("--h", hashHue(name));
        });
    }

    /* ------------------------------------------------------------------
       Jelly on click for anything marked [data-jelly]
       ------------------------------------------------------------------ */
    doc.addEventListener("click", function (e) {
        var t = e.target.closest("[data-jelly]");
        if (t) { jelly(t); }
    });

    /* ------------------------------------------------------------------
       Boot
       ------------------------------------------------------------------ */
    function boot() {
        applyAssetDecorations();
        doc.querySelectorAll(".ob-toast").forEach(decorateToast);
        doc.querySelectorAll(".ob-reveal").forEach(function (el, i) {
            if (!el.style.getPropertyValue("--i")) { el.style.setProperty("--i", Math.min(i, 12)); }
        });
        initCollapse();
        initLists();
        initAssetPicker();
        initNumbers();
        requestAnimationFrame(function () { doc.body.classList.add("ob-ready"); });
    }

    if (doc.readyState === "loading") {
        doc.addEventListener("DOMContentLoaded", boot);
    } else {
        boot();
    }
})();
