/* ShopSphere – small progressive enhancements (the site works without JS too) */
(function () {
    'use strict';
    var $ = function (s, c) { return (c || document).querySelector(s); };
    var $$ = function (s, c) { return Array.prototype.slice.call((c || document).querySelectorAll(s)); };

    /* ---- dark / light theme ---- */
    var themeBtn = $('#themeToggle');
    if (themeBtn) themeBtn.addEventListener('click', function () {
        var next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
        document.documentElement.setAttribute('data-theme', next);
        try { localStorage.setItem('theme', next); } catch (e) {}
    });

    /* ---- mobile menu ---- */
    var burger = $('#navBurger'), links = $('#navLinks');
    if (burger && links) burger.addEventListener('click', function () {
        var open = links.classList.toggle('open');
        burger.setAttribute('aria-expanded', open);
    });

    /* ---- user dropdown on touch devices ---- */
    var um = $('.user-menu');
    if (um) {
        $('.user-btn', um).addEventListener('click', function (e) { e.stopPropagation(); um.classList.toggle('open'); });
        document.addEventListener('click', function () { um.classList.remove('open'); });
    }

    /* ---- toasts: auto-dismiss ---- */
    function dismiss(t) { t.classList.add('hide'); setTimeout(function () { t.remove(); }, 300); }
    $$('.toast').forEach(function (t, i) {
        $('.toast-close', t).addEventListener('click', function () { dismiss(t); });
        setTimeout(function () { dismiss(t); }, 4500 + i * 600);
    });

    /* ---- quantity picker on the product page ---- */
    $$('.qty-picker').forEach(function (box) {
        var input = $('input', box), max = parseInt(box.getAttribute('data-max'), 10) || 10;
        $$('button', box).forEach(function (b) {
            b.addEventListener('click', function () {
                var v = (parseInt(input.value, 10) || 1) + parseInt(b.getAttribute('data-step'), 10);
                input.value = Math.min(max, Math.max(1, v));
            });
        });
        input.addEventListener('change', function () {
            input.value = Math.min(max, Math.max(1, parseInt(input.value, 10) || 1));
        });
    });

    /* ---- listing filters: submit when a select / checkbox changes ---- */
    $$('[data-autosubmit]').forEach(function (el) {
        el.addEventListener('change', function () { el.form.submit(); });
    });

    /* ---- confirm dialogs for destructive buttons ---- */
    $$('[data-confirm]').forEach(function (el) {
        el.addEventListener('click', function (e) { if (!window.confirm(el.getAttribute('data-confirm'))) e.preventDefault(); });
    });

    /* ---- prevent double submits (double orders / double adds) ---- */
    $$('form').forEach(function (f) {
        f.addEventListener('submit', function () {
            var b = $('button[type="submit"]:not([name])', f);
            if (b && !f.hasAttribute('data-allow-resubmit')) setTimeout(function () { b.disabled = true; }, 0);
        });
    });
    window.addEventListener('pageshow', function (e) { if (e.persisted) $$('button[type="submit"]').forEach(function (b) { b.disabled = false; }); });

    /* ---- back to top ---- */
    var top = $('#toTop');
    if (top) {
        window.addEventListener('scroll', function () { top.classList.toggle('show', window.scrollY > 500); }, { passive: true });
        top.addEventListener('click', function () { window.scrollTo({ top: 0, behavior: 'smooth' }); });
    }
})();
