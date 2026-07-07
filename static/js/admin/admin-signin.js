tailwind.config = {
            darkMode: "class",
            theme: {
                extend: {
                    "colors": {
                        "outline": "#926e6a",
                        "on-primary": "#ffffff",
                        "primary-fixed-dim": "#ffb4ab",
                        "surface-bright": "#f7f9fb",
                        "primary": "#ff3131",
                        "on-background": "#191c1e",
                        "error-container": "#ffdad6",
                        "tertiary-container": "#66768d",
                        "on-secondary-fixed": "#131b2e",
                        "on-tertiary-fixed-variant": "#38485d",
                        "on-secondary": "#ffffff",
                        "background": "#ffffff",
                        "tertiary-fixed-dim": "#b7c8e1",
                        "on-surface-variant": "#5e3f3c",
                        "surface-tint": "#ff3131",
                        "on-error-container": "#93000a",
                        "inverse-surface": "#2d3133",
                        "tertiary-fixed": "#d3e4fe",
                        "on-tertiary-fixed": "#0b1c30",
                        "on-surface": "#191c1e",
                        "on-secondary-container": "#5c647a",
                        "surface-container-low": "#f2f4f6",
                        "secondary": "#565e74",
                        "on-tertiary-container": "#fdfcff",
                        "on-primary-fixed-variant": "#93000c",
                        "surface-container-lowest": "#ffffff",
                        "tertiary": "#4d5d73",
                        "secondary-fixed": "#dae2fd",
                        "secondary-container": "#dae2fd",
                        "surface-container-highest": "#e0e3e5",
                        "on-error": "#ffffff",
                        "surface": "#f7f9fb",
                        "inverse-primary": "#ffb4ab",
                        "surface-variant": "#e0e3e5",
                        "surface-dim": "#d8dadc",
                        "secondary-fixed-dim": "#bec6e0",
                        "on-primary-container": "#fffbff",
                        "error": "#ba1a1a",
                        "inverse-on-surface": "#eff1f3",
                        "surface-container": "#eceef0",
                        "primary-container": "#ff3131",
                        "on-secondary-fixed-variant": "#3f465c",
                        "on-primary-fixed": "#410002",
                        "surface-container-high": "#e6e8ea",
                        "on-tertiary": "#ffffff",
                        "primary-fixed": "#ffdad6",
                        "outline-variant": "#e7bcb8"
                    },
                    "borderRadius": {
                        "DEFAULT": "0.125rem",
                        "lg": "0.25rem",
                        "xl": "0.5rem",
                        "full": "0.75rem"
                    },
                    "spacing": {
                        "unit": "8px",
                        "stack-md": "16px",
                        "stack-sm": "8px",
                        "margin-desktop": "40px",
                        "container-max": "1280px",
                        "margin-mobile": "16px",
                        "stack-lg": "32px",
                        "gutter": "24px"
                    },
                    "fontFamily": {
                        "headline-lg": ["Hanken Grotesk"],
                        "display-lg": ["Hanken Grotesk"],
                        "headline-md": ["Hanken Grotesk"],
                        "body-lg": ["Hanken Grotesk"],
                        "label-sm": ["JetBrains Mono"],
                        "headline-lg-mobile": ["Hanken Grotesk"],
                        "body-md": ["Hanken Grotesk"]
                    },
                    "fontSize": {
                        "headline-lg": ["32px", {"lineHeight": "40px", "letterSpacing": "-0.01em", "fontWeight": "600"}],
                        "display-lg": ["48px", {"lineHeight": "56px", "letterSpacing": "-0.02em", "fontWeight": "700"}],
                        "headline-md": ["24px", {"lineHeight": "32px", "fontWeight": "600"}],
                        "body-lg": ["18px", {"lineHeight": "28px", "fontWeight": "400"}],
                        "label-sm": ["12px", {"lineHeight": "16px", "letterSpacing": "0.05em", "fontWeight": "500"}],
                        "headline-lg-mobile": ["24px", {"lineHeight": "32px", "fontWeight": "600"}],
                        "body-md": ["16px", {"lineHeight": "24px", "fontWeight": "400"}]
                    }
                }
            }
        }

// Micro-interaction for input focus using the vibrant brand red
        document.querySelectorAll('input').forEach(input => {
            input.addEventListener('focus', () => {
                input.parentElement.parentElement.querySelector('label').classList.add('text-primary');
            });
            input.addEventListener('blur', () => {
                input.parentElement.parentElement.querySelector('label').classList.remove('text-primary');
            });
        });
