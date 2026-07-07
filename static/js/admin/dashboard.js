tailwind.config = {
        darkMode: "class",
        theme: {
          extend: {
            "colors": {
                    "on-surface": "#191c1d",
                    "surface-container-highest": "#e1e3e4",
                    "surface": "#f8f9fa",
                    "surface-container": "#edeeef",
                    "secondary-fixed": "#e2e2e5",
                    "inverse-on-surface": "#f0f1f2",
                    "outline": "#7e7576",
                    "on-secondary-fixed": "#1a1c1e",
                    "primary-fixed": "#e2e2e2",
                    "surface-tint": "#5e5e5e",
                    "on-primary-container": "#848484",
                    "surface-dim": "#d9dadb",
                    "surface-variant": "#e1e3e4",
                    "success-green": "#16A34A",
                    "surface-white": "#FFFFFF",
                    "on-tertiary": "#ffffff",
                    "surface-container-high": "#e7e8e9",
                    "on-tertiary-fixed": "#410002",
                    "inverse-primary": "#c6c6c6",
                    "on-primary-fixed": "#1b1b1b",
                    "tertiary": "#000000",
                    "outline-variant": "#cfc4c5",
                    "inverse-surface": "#2e3132",
                    "secondary": "#5d5e61",
                    "on-error-container": "#93000a",
                    "on-surface-variant": "#4c4546",
                    "on-secondary-container": "#616265",
                    "tertiary-fixed": "#ffdad6",
                    "border-subtle": "#E2E2E5",
                    "tertiary-container": "#410002",
                    "on-primary-fixed-variant": "#474747",
                    "surface-container-low": "#f3f4f5",
                    "error-container": "#ffdad6",
                    "on-background": "#191c1d",
                    "on-tertiary-container": "#fc2f2f",
                    "on-error": "#ffffff",
                    "vibrant-red": "#FF3131",
                    "surface-bright": "#f8f9fa",
                    "primary-fixed-dim": "#c6c6c6",
                    "surface-container-lowest": "#ffffff",
                    "on-tertiary-fixed-variant": "#93000c",
                    "secondary-fixed-dim": "#c6c6c9",
                    "on-primary": "#ffffff",
                    "secondary-container": "#e0dfe3",
                    "on-secondary-fixed-variant": "#45474a",
                    "tertiary-fixed-dim": "#ffb4ab",
                    "background": "#f8f9fa",
                    "primary-container": "#1b1b1b",
                    "on-secondary": "#ffffff",
                    "primary": "#000000",
                    "divider": "#E0DFE3",
                    "error": "#ba1a1a"
            },
            "borderRadius": {
                    "DEFAULT": "0.125rem",
                    "lg": "0.25rem",
                    "xl": "0.5rem",
                    "full": "0.75rem"
            },
            "spacing": {
                    "stack-md": "12px",
                    "header-height": "64px",
                    "margin-mobile": "16px",
                    "gutter": "24px",
                    "stack-sm": "4px",
                    "margin-desktop": "40px",
                    "stack-lg": "24px",
                    "sidebar-width": "256px"
            },
            "fontFamily": {
                    "headline-lg-mobile": ["Inter"],
                    "headline-lg": ["Inter"],
                    "label-lg": ["Inter"],
                    "display-lg": ["Inter"],
                    "body-md": ["Inter"],
                    "body-lg": ["Inter"],
                    "title-lg": ["Inter"],
                    "headline-md": ["Inter"],
                    "label-sm": ["Inter"]
            },
            "fontSize": {
                    "headline-lg-mobile": ["24px", {"lineHeight": "32px", "fontWeight": "600"}],
                    "headline-lg": ["32px", {"lineHeight": "40px", "fontWeight": "600"}],
                    "label-lg": ["12px", {"lineHeight": "16px", "letterSpacing": "0.05em", "fontWeight": "600"}],
                    "display-lg": ["48px", {"lineHeight": "56px", "letterSpacing": "-0.02em", "fontWeight": "600"}],
                    "body-md": ["14px", {"lineHeight": "20px", "fontWeight": "400"}],
                    "body-lg": ["16px", {"lineHeight": "24px", "fontWeight": "400"}],
                    "title-lg": ["20px", {"lineHeight": "28px", "fontWeight": "600"}],
                    "headline-md": ["24px", {"lineHeight": "32px", "fontWeight": "600"}],
                    "label-sm": ["11px", {"lineHeight": "14px", "letterSpacing": "0.02em", "fontWeight": "500"}]
            }
          }
        }
      }

// Dashboard Interaction Logic
document.addEventListener('DOMContentLoaded', () => {
    const clientCompanySearch = document.getElementById('clientCompanySearch');
    const targetCompanySearch = document.getElementById('targetCompanySearch');
    const emptyState = document.getElementById('emptyRequestLog');
    
    const pendingCount = document.getElementById('pendingRequestCount');
    const assignedCount = document.getElementById('assignedRequestCount');
    const completedCount = document.getElementById('completedRequestCount');
    const deliveredCount = document.getElementById('deliveredRequestCount');

    const pendingCard = document.getElementById('pendingRequestCard');
    const assignedCard = document.getElementById('assignedRequestCard');
    const completedCard = document.getElementById('completedRequestCard');
    const deliveredCard = document.getElementById('deliveredRequestCard');

    let currentStatusFilter = 'all';

    function setActiveCard(status) {
        // Clear all active states
        const cards = [
            { el: pendingCard, activeClass: 'border-amber-500', bgClass: 'bg-amber-50/50' },
            { el: assignedCard, activeClass: 'border-blue-500', bgClass: 'bg-blue-50/50' },
            { el: completedCard, activeClass: 'border-green-500', bgClass: 'bg-green-50/50' },
            { el: deliveredCard, activeClass: 'border-indigo-500', bgClass: 'bg-indigo-50/50' }
        ];

        cards.forEach(card => {
            if (card.el) {
                card.el.classList.remove(card.activeClass, card.bgClass, 'shadow-md', 'scale-[1.02]');
                card.el.classList.add('border-border-subtle');
                // Hide the bottom accent bar by default
                const bar = card.el.querySelector('.absolute.bottom-0');
                if (bar) bar.classList.replace('opacity-100', 'opacity-0');
            }
        });

        const activeMap = {
            'pending': cards[0],
            'assigned': cards[1],
            'completed': cards[2],
            'delivered': cards[3]
        };

        const active = activeMap[status];
        if (active && active.el) {
            active.el.classList.remove('border-border-subtle');
            active.el.classList.add(active.activeClass, active.bgClass, 'shadow-md', 'scale-[1.02]');
            const bar = active.el.querySelector('.absolute.bottom-0');
            if (bar) bar.classList.replace('opacity-0', 'opacity-100');
        }
    }

    function filterRequests() {
        const rows = document.querySelectorAll('.request-log-row');
        const clientTerm = (clientCompanySearch?.value || '').trim().toLowerCase();
        const targetTerm = (targetCompanySearch?.value || '').trim().toLowerCase();
        
        let visibleRows = 0;
        let pendingRows = 0;
        let assignedRows = 0;
        let completedRows = 0;
        let deliveredRows = 0;

        rows.forEach(row => {
            const rowStatus = row.getAttribute('data-status');
            const rowClient = (row.getAttribute('data-client') || '').toLowerCase();
            const rowTarget = (row.getAttribute('data-target') || '').toLowerCase();
            const rowAssigned = (row.getAttribute('data-assigned') || 'unassigned').trim().toLowerCase();
            const isAssigned = rowAssigned !== 'unassigned';

            const matchesClient = !clientTerm || rowClient.includes(clientTerm);
            const matchesTarget = !targetTerm || rowTarget.includes(targetTerm);
            
            let matchesStatus = false;
            if (currentStatusFilter === 'all') {
                matchesStatus = true;
            } else if (currentStatusFilter === 'assigned') {
                matchesStatus = isAssigned;
            } else if (currentStatusFilter === 'completed') {
                matchesStatus = (rowStatus === 'completed' || rowStatus === 'delivered');
            } else {
                matchesStatus = rowStatus === currentStatusFilter;
            }

            if (matchesClient && matchesTarget && matchesStatus) {
                row.classList.remove('hidden');
                visibleRows++;
            } else {
                row.classList.add('hidden');
            }

            // Update counts based on search terms regardless of status filter
            if (matchesClient && matchesTarget) {
                if (rowStatus === 'pending') pendingRows++;
                if (isAssigned) assignedRows++;
                if (rowStatus === 'completed') completedRows++;
                if (rowStatus === 'delivered') {
                    deliveredRows++;
                    completedRows++;
                }
            }
        });

        // Toggle empty state
        if (visibleRows === 0) {
            emptyState.classList.remove('hidden');
            emptyState.classList.add('table-row');
        } else {
            emptyState.classList.add('hidden');
            emptyState.classList.remove('table-row');
        }

        if (assignedCount) assignedCount.textContent = assignedRows;
        if (pendingCount) pendingCount.textContent = pendingRows;
        if (completedCount) completedCount.textContent = completedRows;
        if (deliveredCount) deliveredCount.textContent = deliveredRows;
    }

    if (clientCompanySearch) clientCompanySearch.addEventListener('input', filterRequests);
    if (targetCompanySearch) targetCompanySearch.addEventListener('input', filterRequests);

    if (pendingCard) pendingCard.addEventListener('click', () => {
        currentStatusFilter = 'pending';
        setActiveCard('pending');
        filterRequests();
    });
    if (assignedCard) assignedCard.addEventListener('click', () => {
        currentStatusFilter = 'assigned';
        setActiveCard('assigned');
        filterRequests();
    });
    if (completedCard) completedCard.addEventListener('click', () => {
        currentStatusFilter = 'completed';
        setActiveCard('completed');
        filterRequests();
    });
    if (deliveredCard) deliveredCard.addEventListener('click', () => {
        currentStatusFilter = 'delivered';
        setActiveCard('delivered');
        filterRequests();
    });

    // Set initial active card
    setActiveCard('all');
    filterRequests();

    // Initialize Pagination
    if (window.initTablePagination) {
        window.initTablePagination({
            tableBodyId: "requestLogBody",
            footerContainerId: "dashboard-pagination-footer",
            itemsPerPage: 10
        });
    }
});
