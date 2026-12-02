// Asegurarnos de que el objeto tailwind exista antes de que cargue el CDN
window.tailwind = window.tailwind || {};

window.tailwind.config = {
    darkMode: "class",
    theme: {
        extend: {
            "colors": {
                "on-tertiary-container": "#c60d11",
                "on-tertiary-fixed": "#410001",
                "surface-tint": "#00e46b",
                "tertiary-fixed": "#ffdad5",
                "surface-container-high": "#222a3d",
                "error": "#ffb4ab",
                "on-background": "#dae2fd",
                "primary-fixed": "#66ff8f",
                "tertiary-container": "#ffd6d0",
                "on-secondary-fixed-variant": "#564500",
                "on-tertiary": "#690003",
                "inverse-surface": "#dae2fd",
                "primary-container": "#32ff7e",
                "background": "#0b1326",
                "surface-container-lowest": "#060e20",
                "on-primary-container": "#007232",
                "secondary": "#ffd32d",
                "surface-dim": "#0b1326",
                "surface-variant": "#2d3449",
                "secondary-fixed": "#ffe081",
                "surface-bright": "#31394d",
                "on-error-container": "#ffdad6",
                "on-tertiary-fixed-variant": "#930006",
                "surface": "#0b1326",
                "on-surface": "#dae2fd",
                "primary": "#f3fff0",
                "on-primary-fixed": "#00210a",
                "primary-fixed-dim": "#00e46b",
                "outline": "#849583",
                "surface-container-highest": "#2d3449",
                "surface-container-low": "#131b2e",
                "on-primary": "#003915",
                "secondary-container": "#e1b700",
                "on-secondary-container": "#5b4900",
                "on-primary-fixed-variant": "#005322",
                "tertiary-fixed-dim": "#ffb4aa",
                "on-secondary": "#3c2f00",
                "secondary-fixed-dim": "#edc216",
                "inverse-primary": "#006d2f",
                "error-container": "#93000a",
                "on-error": "#690005",
                "outline-variant": "#3b4b3c",
                "surface-container": "#171f33",
                "on-surface-variant": "#bacbb8",
                "tertiary": "#fffaff",
                "inverse-on-surface": "#283044",
                "on-secondary-fixed": "#231b00"
            },
            "borderRadius": {
                "DEFAULT": "0.25rem",
                "lg": "0.5rem",
                "xl": "0.75rem",
                "full": "9999px"
            },
            "spacing": {
                "md": "24px",
                "sm": "12px",
                "margin-mobile": "20px",
                "margin-desktop": "48px",
                "base": "8px",
                "lg": "40px",
                "xl": "64px",
                "gutter": "16px",
                "xs": "4px"
            },
            "fontFamily": {
                "body-lg": ["Hanken Grotesk"],
                "label-caps": ["JetBrains Mono"],
                "display-lg": ["Anybody"],
                "headline-md": ["Anybody"],
                "display-lg-mobile": ["Anybody"],
                "stat-value": ["Anybody"],
                "headline-lg": ["Anybody"],
                "body-md": ["Hanken Grotesk"]
            },
            "fontSize": {
                "body-lg": ["18px", {"lineHeight": "28px", "fontWeight": "400"}],
                "label-caps": ["12px", {"lineHeight": "16px", "fontWeight": "700"}],
                "display-lg": ["48px", {"lineHeight": "52px", "letterSpacing": "-0.02em", "fontWeight": "800"}],
                "headline-md": ["24px", {"lineHeight": "28px", "fontWeight": "700"}],
                "display-lg-mobile": ["36px", {"lineHeight": "40px", "letterSpacing": "-0.02em", "fontWeight": "800"}],
                "stat-value": ["20px", {"lineHeight": "24px", "fontWeight": "800"}],
                "headline-lg": ["32px", {"lineHeight": "36px", "fontWeight": "700"}],
                "body-md": ["16px", {"lineHeight": "24px", "fontWeight": "400"}]
            }
        }
    }
};
