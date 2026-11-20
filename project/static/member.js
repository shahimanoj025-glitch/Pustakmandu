
'use strict';

// ========================================
// PUSTAKMANDU - MEMBER PORTAL
// Presentation Layer (JavaScript)
// ========================================

// Get an HTML element by its ID.
const $ = (id) => document.getElementById(id);

// Authentication and request state.
let token = '';
let memberRequestGeneration = 0;
let memberSessionGeneration = 0;

// Format IDs without changing MySQL primary keys.
// Example: 2 becomes 00002.
function formatMemberId(id) {
    if (id === null || id === undefined || id === '') {
        return '—';
    }
    return String(id).padStart(5, '0');
}

// Prevent unsafe HTML from being inserted into tables.
function safe(value) {
    return String(value ?? '').replace(/[&<>"']/g, (char) => ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;'
    }[char]));
}

// ========================================
// 1. API COMMUNICATION
// ========================================

async function api(path, options = {}) {
    const response = await fetch(path, {
        credentials: 'same-origin',
        cache: 'no-store',
        ...options,
        headers: {
            'Content-Type': 'application/json',
            'X-CSRF-Token': token,
            ...(options.headers || {})
        }
    });

    let data;

    try {
        data = await response.json();
    } catch {
        throw new Error(
            'Server error. Check the Flask terminal.'
        );
    }

    if (!response.ok) {
        const error = new Error(
            data.error || 'Request failed.'
        );
        error.status = response.status;
        throw error;
    }

    return data;
}

// Display a success or error message.
function message(id, text, error = false) {
    const element = $(id);
    if (!element) return;

    element.textContent = text;
    element.className = text
        ? 'public-alert ' + (error ? 'error' : 'success')
        : 'public-alert';
}

// ========================================
// 2. SHOW MEMBER LOGIN
// ========================================

function showLogin() {
    // Cancel outstanding dashboard requests.
    ++memberRequestGeneration;

    $('member-login').style.display = 'block';
    $('member-dashboard').style.display = 'none';
    $('member-logout').hidden = true;

    // Remove private information from the previous user.
    $('welcome').textContent = '';
    $('member-subtitle').textContent = '';

    $('my-loans').replaceChildren();
    $('my-registrations').replaceChildren();

    $('member-event-select').replaceChildren(
        new Option('Choose an event', '')
    );

    message('member-action-message', '');
}

// ========================================
// 3. MEMBER DASHBOARD
// ========================================

async function showDashboard() {
    const requestId = ++memberRequestGeneration;

    // Hide both views during authentication checks.
    $('member-login').style.display = 'none';
    $('member-dashboard').style.display = 'none';
    $('member-logout').hidden = true;

    try {
        // The Flask endpoint requires an authenticated member.
        const data = await api('/api/member/dashboard');

        if (requestId !== memberRequestGeneration) return;

        if (!data.profile) {
            throw new Error('Member profile not found.');
        }

        const profile = data.profile;
        const loans = Array.isArray(data.loans)
            ? data.loans
            : [];
        const registrations = Array.isArray(data.registrations)
            ? data.registrations
            : [];

        // ========================================
        // MEMBER INFORMATION
        // ========================================

        $('welcome').textContent =
            'Hello, ' + profile.full_name + '.';

        $('member-subtitle').textContent =
            'Member ID: ' +
            formatMemberId(profile.member_id) +
            ' · Membership expires: ' +
            profile.expiry_date;

        // ========================================
        // BORROWED BOOKS AND FINES
        // ========================================

        $('my-loans').innerHTML = loans.length
            ? loans.map((loan) => {
                const fine = Number(loan.fine_dkk || 0);

                const status = loan.is_returned
                    ? 'Returned'
                    : 'On loan';

                const fineText = fine > 0
                    ? ' · ' + fine.toFixed(2) + ' DKK fine'
                    : '';

                return `
                    <tr>
                        <td>${safe(loan.title)}</td>
                        <td>${safe(loan.borrow_date)}</td>
                        <td>${safe(loan.due_date)}</td>
                        <td>
                            ${safe(status)}
                            ${safe(fineText)}
                        </td>
                    </tr>
                `;
            }).join('')
            : `
                <tr>
                    <td colspan="4">
                        No borrowing records found.
                    </td>
                </tr>
            `;

        // ========================================
        // EVENT REGISTRATIONS
        // ========================================

        $('my-registrations').innerHTML =
            registrations.length
                ? registrations.map((registration) => {
                    const cancelled =
                        Boolean(registration.is_cancelled);

                    return `
                        <tr>
                            <td>${safe(registration.event_title)}</td>
                            <td>${safe(registration.event_date)}</td>
                            <td>
                                ${cancelled
                                    ? 'Cancelled'
                                    : 'Registered'}
                            </td>
                            <td>
                                ${cancelled ? '' : `
                                    <button
                                        type="button"
                                        data-cancel="${Number(
                                            registration.registration_id
                                        )}"
                                    >
                                        Cancel
                                    </button>
                                `}
                            </td>
                        </tr>
                    `;
                }).join('')
                : `
                    <tr>
                        <td colspan="4">
                            No event registrations found.
                        </td>
                    </tr>
                `;

        // ========================================
        // AVAILABLE LIBRARY EVENTS
        // ========================================

        const select = $('member-event-select');

        select.replaceChildren(
            new Option('Choose an event', '')
        );

        // Events are public; a failure here must not
        // prevent a valid member dashboard from opening.
        try {
            const events = await api('/api/public/events');

            if (requestId !== memberRequestGeneration) return;

            if (Array.isArray(events)) {
                events.forEach((event) => {
                    const option = new Option(
                        `${event.event_title} ` +
                        `(${event.remaining_places} places)`,
                        String(event.event_id)
                    );

                    option.disabled =
                        Number(event.remaining_places) <= 0;

                    select.add(option);
                });
            }

        } catch (error) {
            if (requestId !== memberRequestGeneration) return;

            message(
                'member-action-message',
                'Events could not be loaded: ' + error.message,
                true
            );
        }

        if (requestId !== memberRequestGeneration) return;

        // ========================================
        // DISPLAY AUTHENTICATED DASHBOARD
        // ========================================

        $('member-login').style.display = 'none';
        $('member-dashboard').style.display = 'block';

        // Sign out is visible only to authenticated members.
        $('member-logout').hidden = false;

        message('member-login-message', '');

    } catch (error) {
        if (requestId !== memberRequestGeneration) return;

        // No valid private dashboard is displayed on failure.
        showLogin();

        message(
            'member-login-message',
            error.status === 401 || error.status === 403
                ? 'Please sign in to access your account.'
                : error.message,
            true
        );
    }
}

// ========================================
// 4. CHECK MEMBER SESSION
// ========================================

async function init() {
    const requestId = ++memberSessionGeneration;

    showLogin();

    try {
        const data = await api('/api/member/session');

        if (requestId !== memberSessionGeneration) return;

        token = data.csrf_token || '';

        if (data.member) {
            await showDashboard();
        } else {
            showLogin();
        }

    } catch (error) {
        if (requestId !== memberSessionGeneration) return;

        showLogin();

        message(
            'member-login-message',
            error.message,
            true
        );
    }
}

// ========================================
// 5. MEMBER LOGIN
// ========================================

$('member-login-form').addEventListener(
    'submit',
    async (event) => {
        event.preventDefault();

        ++memberSessionGeneration;

        // Save the form reference before awaiting.
        const loginForm = event.currentTarget;
        const form = new FormData(loginForm);

        const memberId = String(
            form.get('member_id') || ''
        ).trim();

        const password = String(
            form.get('password') || ''
        );

        showLogin();
        message('member-login-message', '');

        // 00002 is accepted as Member ID 2.
        if (!/^\d+$/.test(memberId) || Number(memberId) <= 0) {
            message(
                'member-login-message',
                'Enter a valid Member ID.',
                true
            );
            return;
        }

        if (!password) {
            message(
                'member-login-message',
                'Enter your password.',
                true
            );
            return;
        }

        try {
            const data = await api('/api/member/login', {
                method: 'POST',
                body: JSON.stringify({
                    member_id: String(Number(memberId)),
                    password
                })
            });

            token = data.csrf_token || token;

            // Only clear the form after successful login.
            loginForm.reset();

            await showDashboard();

        } catch (error) {
            showLogin();

            message(
                'member-login-message',
                error.message,
                true
            );
        }
    }
);

// ========================================
// 6. MEMBER LOGOUT
// ========================================

async function logout() {
    ++memberSessionGeneration;

    try {
        const data = await api('/api/member/logout', {
            method: 'POST',
            body: '{}'
        });

        token = data.csrf_token || '';

        showLogin();

        $('member-login-form').reset();

        message(
            'member-login-message',
            'You have signed out successfully.'
        );

        return true;

    } catch (error) {
        message(
            'member-action-message',
            error.message,
            true
        );

        return false;
    }
}

$('member-logout').addEventListener(
    'click',
    async () => {
        await logout();
    }
);

// ========================================
// 7. REGISTER FOR AN EVENT
// ========================================

$('member-event-register').addEventListener(
    'click',
    async () => {
        const eventId = $('member-event-select').value;

        if (!eventId) {
            message(
                'member-action-message',
                'Choose an event first.',
                true
            );
            return;
        }

        try {
            await api(
                '/api/member/events/' +
                encodeURIComponent(eventId) +
                '/register',
                {
                    method: 'POST',
                    body: '{}'
                }
            );

            await showDashboard();

            message(
                'member-action-message',
                'Event registration successful.'
            );

        } catch (error) {
            message(
                'member-action-message',
                error.message,
                true
            );
        }
    }
);

// ========================================
// 8. CANCEL EVENT REGISTRATION
// ========================================

$('my-registrations').addEventListener(
    'click',
    async (event) => {
        const button = event.target.closest('[data-cancel]');

        if (!button) return;

        if (!confirm('Cancel this event registration?')) {
            return;
        }

        try {
            await api(
                '/api/member/registrations/' +
                encodeURIComponent(button.dataset.cancel) +
                '/cancel',
                {
                    method: 'POST',
                    body: '{}'
                }
            );

            await showDashboard();

            message(
                'member-action-message',
                'Event registration cancelled.'
            );

        } catch (error) {
            message(
                'member-action-message',
                error.message,
                true
            );
        }
    }
);

// ========================================
// 9. BACK TO LIBRARY
// ========================================

// Returning to the public library signs the member out,
// as requested. Other public pages retain normal navigation.
const backLink = document.querySelector(
    '.member-header .nav-links a[href="/"]'
);

if (backLink) {
    backLink.addEventListener('click', async (event) => {
        event.preventDefault();

        // Do not leave the private dashboard visible.
        const success = await logout();

        if (success) {
            window.location.assign('/');
        }
    });
}

// ========================================
// 10. RECHECK SESSION ON PAGE RESTORE
// ========================================

// Handle the browser restoring a previously visited page.
window.addEventListener('pageshow', (event) => {
    if (event.persisted) {
        init();
    }
});

// ========================================
// 11. START MEMBER PORTAL
// ========================================

init();
