---
version: alpha
name: TutorIA — Sistema Tutor Multiagente
description: Design tokens and UI language extracted from the TutorIA Figma file (Projeto-IA-Mestrado, Tela 01 - Boas-vindas).
colors:
  primary: "#2563EB"
  primary-soft: "#EFF6FF"
  primary-border: "#BFDBFE"
  primary-text: "#1D4ED8"
  tutor-dot: "#3B82F6"
  secondary: "#4F46E5"
  secondary-soft: "#EEF2FF"
  guide: "#10B981"
  guide-soft: "#ECFDF5"
  guide-border: "#A7F3D0"
  guide-text: "#047857"
  dashboard-accent: "#D97706"
  dashboard-soft: "#FFFBEB"
  surface: "#FFFFFF"
  background: "#F8FAFC"
  surface-muted: "#F1F5F9"
  border-subtle: "#E2E8F0"
  border-strong: "#CBD5E1"
  on-surface: "#0F172A"
  on-surface-strong: "#1E293B"
  on-surface-secondary: "#475569"
  on-surface-muted: "#64748B"
typography:
  headline-lg:
    fontFamily: Inter
    fontSize: 36px
    fontWeight: 700
    lineHeight: 1.11
    letterSpacing: -0.9px
  headline-sm:
    fontFamily: Inter
    fontSize: 18px
    fontWeight: 700
    lineHeight: 1.25
  card-title:
    fontFamily: Inter
    fontSize: 18px
    fontWeight: 600
    lineHeight: 1.56
  body-lg:
    fontFamily: Inter
    fontSize: 18px
    fontWeight: 400
    lineHeight: 1.56
  body-sm:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: 400
    lineHeight: 1.43
  label-sm:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: 600
    lineHeight: 1.33
  label-xs:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: 500
    lineHeight: 1.33
  caption:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: 400
    lineHeight: 1.33
rounded:
  md: 12px
  lg: 16px
  full: 9999px
spacing:
  xs: 4px
  sm: 6px
  md: 12px
  lg: 20px
  xl: 24px
  2xl: 32px
components:
  header:
    backgroundColor: "{colors.surface}"
    height: 64px
    padding: 32px
  brand-badge:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.surface}"
    rounded: "{rounded.md}"
    size: 36px
  nav-pill-dashboard:
    backgroundColor: "{colors.surface-muted}"
    textColor: "{colors.on-surface-strong}"
    rounded: "{rounded.full}"
    typography: "{typography.label-sm}"
  status-pill-tutor:
    backgroundColor: "{colors.primary-soft}"
    textColor: "{colors.primary-text}"
    rounded: "{rounded.full}"
    typography: "{typography.label-xs}"
  status-pill-guide:
    backgroundColor: "{colors.guide-soft}"
    textColor: "{colors.guide-text}"
    rounded: "{rounded.full}"
    typography: "{typography.label-xs}"
  home-card:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.lg}"
    padding: 24px
---

# TutorIA — Sistema Tutor Multiagente

## Overview
TutorIA is an academic multi-agent intelligent tutoring system built for a graduate AI course. The Home (welcome) screen introduces the learner to the two core entry points—practical problem solving with multi-agent support and the real-time performance dashboard—using a calm, crisp, high-legibility light interface anchored by clear semantic badges for each active agent.

## Colors
- **Primary (`#2563EB`)**: Brand mark background (`T`) and primary system anchor.
- **Agent Tutor Semantic (`#EFF6FF` / `#BFDBFE` / `#3B82F6` / `#1D4ED8`)**: Soft blue pill identifying the Tutor Agent.
- **Agent Guide Semantic (`#ECFDF5` / `#A7F3D0` / `#10B981` / `#047857`)**: Soft emerald pill identifying the Guide Agent (hints).
- **Problems Card Accent (`#4F46E5` on `#EEF2FF`)**: Direct Figma specification for the programming/logic problems card icon container and CTA label.
- **Dashboard Card Accent (`#D97706` on `#FFFBEB`)**: Warm amber accent for performance metrics icon container and CTA label.
- **Canvas & Surfaces (`#F8FAFC` / `#FFFFFF` / `#F1F5F9`)**: Cool slate canvas separating pure white header and elevated cards.
- **Text Hierarchy (`#0F172A`, `#1E293B`, `#475569`, `#64748B`)**: High-contrast slate scale for titles, body copy, and secondary metadata.

## Typography
All UI copy on TutorIA screens uses **Inter** with tight display tracking (`-0.9px`) on the 36px welcome headline, 18px semi-bold card titles, 14px slate descriptions, and 12px medium/semibold badges and card CTAs.

## Layout
- Full-viewport column shell (`min-h-screen flex flex-col`) with a sticky/fixed-height `64px` top header (`px-8` on desktop, responsive horizontal padding on smaller viewports).
- Main workspace centers a `max-w-[672px]` container vertically and horizontally with `32px` vertical rhythm between the welcome header and the 2-column card row (`gap-5`, collapsing to 1 column on narrow mobile screens).

## Elevation & Depth
- Flat tonal contrast between the `#F8FAFC` canvas and `#FFFFFF` cards, paired with crisp `1px` `#E2E8F0` borders and minimal ambient drop shadow (`0px 1px 1px rgba(0,0,0,0.05)`).
- Interactive hover states gently strengthen border contrast and elevation while respecting `prefers-reduced-motion`.

## Shapes
- **Cards**: `16px` radius (`rounded-2xl`) for primary navigation cards.
- **Icon Badges & Brand Mark**: `12px` radius (`rounded-xl`), `36×36` (brand) and `44×44` (card icons).
- **Header Pills**: Full pill radius (`9999px`) for navigation buttons and agent status indicators.

## Components
- **TutorHeader**: 64px top bar with left-aligned brand identity (`T` badge + `TutorIA` + `Sistema Tutor Multiagente`) and right-aligned `Dashboard` button plus `Agente Tutor` and `Agente Guia (Dicas)` status pills.
- **HomeActionCard**: Interactive anchor card (`min-h-[218px]`, `p-6`) displaying a `44×44` tinted icon tile, title, concise description, and bottom-aligned directional CTA (`→`).

## Do's and Don'ts
- **Do** preserve exact Figma tokens, typography (`Inter`), and the downloaded SVG icon (`24×24`) for the Problems card.
- **Do** keep existing legacy routes (`/pratica`, `/problemas`, `/resultados`, `/metricas`, `/avaliar`) intact and reachable without breaking the dark `logica` DaisyUI theme used on those views.
- **Don't** leave temporary Figma MCP asset URLs in source files; always import local assets from `webapp/src/assets/`.
- **Don't** sacrifice keyboard accessibility (`<a>` links, visible focus rings) for static div click handlers.
