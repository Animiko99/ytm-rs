#!/usr/bin/env python3
"""Apply the desktop-UI-on-iOS patch to a ytm-rs feat/mobile checkout.

Usage: python3 apply_desktop_ui.py <path-to-ytm-rs-source>
"""

import pathlib
import sys

ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "ytm-rs")

PATCHES = [
    (
        "src/ui/mobile_ui.rs",
        '''pub fn mobile_layout(ctx: &egui::Context) -> bool {
    is_mobile_width(cfg!(feature = "mobile"), ctx.viewport_rect().width(), super::dev_var("YTM_MOBILE").is_some())
}''',
        '''pub fn mobile_layout(ctx: &egui::Context) -> bool {
    // iOS build: keep the desktop layout even on phone-sized viewports.
    #[cfg(target_os = "ios")]
    {
        let _ = ctx;
        false
    }
    #[cfg(not(target_os = "ios"))]
    {
        is_mobile_width(cfg!(feature = "mobile"), ctx.viewport_rect().width(), super::dev_var("YTM_MOBILE").is_some())
    }
}''',
    ),
    (
        "src/ui/shell.rs",
        '''        let narrowest = if super::titlebar::custom() { 120.0 } else { 240.0 };''',
        '''        let narrowest = if super::titlebar::custom() || cfg!(target_os = "ios") { 120.0 } else { 240.0 };''',
    ),
    (
        "src/ui/mod.rs",
        '''            sidebar_collapsed: get("sidebar_collapsed").is_some_and(|v| v == "1"),''',
        '''            sidebar_collapsed: get("sidebar_collapsed").map_or(cfg!(target_os = "ios"), |v| v == "1"),''',
    ),
    (
        "src/ui/mod.rs",
        '''                let side_margin = egui::Margin { left: 14, right: 14, top: titlebar::top_margin(16, 32.0) + below, bottom: 16 };''',
        '''                let side_margin = egui::Margin {
                    left: 14 + safe.left.round() as i8,
                    right: 14,
                    top: titlebar::top_margin(16, 32.0) + below + safe.top.round() as i8,
                    bottom: 16,
                };''',
    ),
    (
        "src/ui/mod.rs",
        '''            } else {
                egui::Margin { left: 28, right: 0, top: titlebar::top_margin(14, 42.0), bottom: 0 }
            };''',
        '''            } else {
                egui::Margin {
                    left: (safe.left.round() as i8).saturating_add(28),
                    right: safe.right.round() as i8,
                    top: titlebar::top_margin(14, 42.0).saturating_add(safe.top.round() as i8),
                    bottom: 0,
                }
            };''',
    ),
    (
        "src/ui/mod.rs",
        '''        let c = &self.look().chrome;
        if c.player_bar == crate::preset::PlayerBar::Floating { c.bar_height + c.bar_margin[1] } else { c.bar_height }
    }''',
        '''        let safe_bottom = if cfg!(target_os = "ios") { safe_area(ctx).bottom } else { 0.0 };
        let c = &self.look().chrome;
        if c.player_bar == crate::preset::PlayerBar::Floating {
            c.bar_height + c.bar_margin[1] + safe_bottom
        } else {
            c.bar_height + safe_bottom
        }
    }''',
    ),
    (
        "src/ui/mod.rs",
        '''                    if (app_style.bar_border || look.chrome.bar_border_alpha.is_some()) && (look.chrome.bar_np_border || !self.np_open) && !look.chrome.bar_edge_top {
                        f = f.stroke(egui::Stroke::new(1.0, theme::glass(look.chrome.bar_border_alpha.unwrap_or(0.1))));
                    }
                    f''',
        '''                    if (app_style.bar_border || look.chrome.bar_border_alpha.is_some()) && (look.chrome.bar_np_border || !self.np_open) && !look.chrome.bar_edge_top {
                        f = f.stroke(egui::Stroke::new(1.0, theme::glass(look.chrome.bar_border_alpha.unwrap_or(0.1))));
                    }
                    if cfg!(target_os = "ios") {
                        f = f.inner_margin(egui::Margin { left: 0, right: 0, top: 0, bottom: safe.bottom.round() as i8 });
                    }
                    f''',
    ),
    (
        "src/ui/mod.rs",
        '''                        if floating {
                            // Drawn over the page once that's down, for it to frost.
                            floating_slot = Some(ui.max_rect());
                            return;
                        }''',
        '''                        if floating {
                            // Drawn over the page once that's down, for it to frost.
                            let slot = ui.max_rect();
                            let slot = if cfg!(target_os = "ios") { slot.with_max_y(slot.bottom() - safe.bottom) } else { slot };
                            floating_slot = Some(slot);
                            return;
                        }''',
    ),
    (
        "src/ui/mod.rs",
        '''                    let top_pad = 16.0 + if mobile { safe.top } else { 0.0 };''',
        '''                    let top_pad = 16.0 + if mobile || cfg!(target_os = "ios") { safe.top } else { 0.0 };''',
    ),
    (
        "src/ui/mod.rs",
        '''        let layout = if mobile { mini::Layout::Full } else { self.mini.layout(&ctx) };''',
        '''        let layout = if mobile || cfg!(target_os = "ios") { mini::Layout::Full } else { self.mini.layout(&ctx) };''',
    ),
]


def main() -> int:
    if not ROOT.is_dir():
        print(f"error: source directory not found: {ROOT}", file=sys.stderr)
        return 1

    for rel, old, new in PATCHES:
        path = ROOT / rel
        if not path.is_file():
            print(f"error: missing file: {path}", file=sys.stderr)
            return 1
        text = path.read_text(encoding="utf-8")
        if new in text:
            print(f"already patched: {rel}")
            continue
        count = text.count(old)
        if count != 1:
            print(f"error: expected exactly one match in {rel}, found {count}", file=sys.stderr)
            return 1
        path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")
        print(f"patched: {rel}")

    print("done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
