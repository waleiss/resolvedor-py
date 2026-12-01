---
version: alpha
name: TutorIA — Sistema Tutor Multiagente
description: Design tokens and UI language extracted from the TutorIA Figma file (Projeto-IA-Mestrado, Telas 01, 02, 03 e 04).
colors:
  primary: "#2563EB"
  primary-soft: "#EFF6FF"
  primary-badge: "#DBEAFE"
  primary-border: "#BFDBFE"
  primary-text: "#1D4ED8"
  primary-subtitle: "#DBEAFE"
  tutor-dot: "#3B82F6"
  secondary: "#4F46E5"
  secondary-soft: "#EEF2FF"
  guide: "#10B981"
  guide-strong: "#059669"
  guide-soft: "#ECFDF5"
  guide-bubble: "#D1FAE5"
  guide-border: "#A7F3D0"
  guide-text: "#047857"
  guide-chip-text: "#065F46"
  error-strong: "#E11D48"
  error-soft: "#FFF1F2"
  error-badge: "#FFE4E6"
  error-text: "#BE123C"
  dashboard-accent: "#D97706"
  dashboard-soft: "#FFFBEB"
  dashboard-badge: "#FEF3C7"
  surface: "#FFFFFF"
  background: "#F8FAFC"
  surface-muted: "#F1F5F9"
  border-subtle: "#E2E8F0"
  border-strong: "#CBD5E1"
  code-surface: "#0F172A"
  code-text: "#F1F5F9"
  on-surface: "#0F172A"
  on-surface-strong: "#1E293B"
  on-surface-body: "#334155"
  on-surface-secondary: "#475569"
  on-surface-muted: "#64748B"
  placeholder: "#94A3B8"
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
  panel-title:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: 600
    lineHeight: 1.25
  body-lg:
    fontFamily: Inter
    fontSize: 18px
    fontWeight: 400
    lineHeight: 1.56
  body-md:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: 400
    lineHeight: 1.625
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
  micro:
    fontFamily: Inter
    fontSize: 11px
    fontWeight: 500
    lineHeight: 1.5
rounded:
  sm: 8px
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
  challenge-pill:
    backgroundColor: "{colors.surface-muted}"
    textColor: "{colors.on-surface-body}"
    rounded: "{rounded.full}"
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
  tutor-card:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.lg}"
    padding: 24px
  tutor-card-header:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.surface}"
    padding: 20px
  challenge-code-block:
    backgroundColor: "{colors.code-surface}"
    textColor: "{colors.code-text}"
    rounded: "{rounded.sm}"
    padding: 12px
  guide-fab:
    backgroundColor: "{colors.guide-strong}"
    textColor: "{colors.surface}"
    rounded: "{rounded.full}"
  guide-chat-panel:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.lg}"
    width: 384px
---

# TutorIA — Sistema Tutor Multiagente

## Overview
TutorIA is an academic multi-agent intelligent tutoring system built for a graduate AI course. Its light-mode visual language separates responsibilities clearly by semantic color: blue (`#2563EB`) for the Intelligent Tutor Agent (challenge generation & solution evaluation), emerald (`#059669`) for the Guide Agent (floating hint chat without giving away answers), and amber (`#D97706`) for the performance dashboard.

## Colors
- **Primary / Tutor Agent (`#2563EB`, `#1D4ED8`, `#EFF6FF`, `#BFDBFE`, `#DBEAFE`)**: Brand badge, Tutor card header bar, primary submission CTA, and Tutor status pill.
- **Guide Agent (`#059669`, `#10B981`, `#047857`, `#065F46`, `#ECFDF5`, `#D1FAE5`, `#A7F3D0`)**: Floating chat FAB, chat header, agent avatar, hint prompt chips, and inline hint trigger link.
- **Problems Card Accent (`#4F46E5` on `#EEF2FF`)**: Home Problems entry card icon container and CTA label.
- **Dashboard Card Accent (`#D97706` on `#FFFBEB`)**: Performance metrics icon container and CTA label.
- **Canvas, Surfaces & Code Block (`#F8FAFC` / `#FFFFFF` / `#F1F5F9` / `#0F172A`)**: Cool slate canvas separating pure white cards, subtle tinted inner challenge panel (`#F8FAFC`), and high-contrast `#0F172A` code block for logical premises and conclusions.
- **Text Hierarchy (`#0F172A`, `#1E293B`, `#334155`, `#475569`, `#64748B`, `#94A3B8`)**: High-contrast slate scale for titles, body copy, metadata, and input placeholders.

## Typography
All UI copy on TutorIA screens uses **Inter** (`400`, `500`, `600`, `700`), with monospaced rendering for logical formulas inside the `#0F172A` challenge box and inference logs.

## Layout
- Full-viewport column shell (`min-h-screen flex flex-col bg-[#f8fafc]`) with a `64px` white top header (`TutorHeader`) that optionally displays a centered challenge pill (`Desafio #N`).
- **Home (`01`)**: Centered `max-w-[672px]` container with welcome headline and 2-column action cards (`gap-5`).
- **Tutor Environment (`02` / `03`)**: Centered `max-w-[768px]` Tutor card with generous vertical whitespace, compact inline logical symbol bar inside the solution area, unobtrusive modal/drawer access to the Problem Bank and Manual Problem Creator, and a fixed bottom-right floating Guide Agent chat launcher + expandable `384px` chat panel.

## Elevation & Depth
- Clean `1px` `#E2E8F0` borders with subtle `0px 1px 2px rgba(0,0,0,0.05)` card elevation.
- Floating chat button uses `0px 10px 15px -3px rgba(0,0,0,0.1)` and the expanded Guide chat panel uses `0px 25px 50px -12px rgba(0,0,0,0.25)` to sit crisply above the workspace.

## Shapes
- **Cards & Chat Panel**: `16px` (`rounded-[16px]`).
- **Buttons, Inputs & Icon Tiles**: `12px` (`rounded-[12px]`).
- **Challenge Formula Block & Quick Chips**: `8px` (`rounded-[8px]`).
- **Pills, Badges & Floating Chat FAB**: Full pill (`9999px`).

## Components
- **TutorHeader**: 64px top bar with left-aligned brand identity, optional center challenge indicator pill (`Desafio #N`), and right-aligned Dashboard button + active agent pills.
- **TutorEnvironmentCard**: White `max-w-[768px]` card with blue `#2563EB` header (`Agente Tutor Inteligente` + `Gerar Problema`), challenge metadata & `#0F172A` logical argument block, inline logical symbol bar, solution textarea, hint link (`💡 Travou? Abrir chat do Agente Guia`), and primary CTA (`Enviar Solução para o STI →`) plus optional Pipeline 1/2 execution controls.
- **FloatingGuideChat**: Bottom-right `#059669` pill launcher (`Agente Guia (Chat)`) that toggles the `384px` emerald-headed chat panel with hint counter badge, conversation bubbles, quick-hint chips (`Por onde começar?`, `Dica`), and message composer.
- **ProblemBankModal / ManualProblemModal**: Light-themed Figma-styled overlays allowing learners to browse/filter/select challenges from `/problems` or compose custom logical arguments without cluttering the clean Screen 02 workspace.
- **Footer**: Persistent bottom bar rendered across all routes (`TutorIA • Sistema Tutor Multiagente • Projeto da disciplina de IA — Mestrado` + quick links `Início`, `Prática`, `Dashboard`), styled in white `#FFFFFF` with `#E2E8F0` top border on TutorIA screens and automatically adapted to the dark `logica` theme on legacy views.
- **AuthCard (Login / Cadastro)**: Centered `max-w-[440px]` white card (`rounded-[16px]`, `#E2E8F0` border, `#F8FAFC` canvas) with the TutorIA brand mark, clear slate form fields (`rounded-[12px]`, `#CBD5E1` border), and `#2563EB` primary submit action.
- **AccountSettingsView**: Centered `max-w-[768px]` two-card settings page (Dados Pessoais: nome, e-mail, data de nascimento; Segurança: troca de senha) matching the TutorIA light tokens and accessible from `TutorHeader`.

## Do's and Don'ts
- **Do** use the Figma light slate/blue/emerald color system across all TutorIA practice components, modals, symbol bars, and result panels.
- **Do** preserve exact downloaded Figma SVGs at their native icon sizes (`24×24`, `20×20`, `16×16`).
- **Don't** mix legacy dark/yellow DaisyUI card styles into the TutorIA light environment.
- **Don't** overlap the floating Guide chat button with a separate fixed keyboard bar; keep logical symbols integrated inline with the input area.
