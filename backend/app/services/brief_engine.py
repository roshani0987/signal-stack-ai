"""Monday Morning Executive Intelligence Brief generator (evidence-strict, 10 sections)."""

from __future__ import annotations

from datetime import datetime, timezone
from html import escape
from typing import Any, Dict, List


def _format_dt(dt: Any) -> str:
    if dt is None:
        return "Not published on source"
    if isinstance(dt, datetime):
        return dt.strftime("%Y-%m-%d %H:%M UTC")
    return str(dt)


def _serialize_signal(rec: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": rec["id"],
        "title": rec["title"],
        "category": rec["category"],
        "original_source": rec["source_name"],
        "direct_url": rec["source_url"],
        "publication_date": _format_dt(rec.get("published_at")),
        "discovery_date": _format_dt(rec.get("discovered_at")),
        "evidence_snippet": rec.get("evidence_snippet") or "",
        "verification_status": rec.get("verification_status") or "VERIFIED_PUBLIC_SOURCE",
        "business_impact": rec.get("potential_impact") or "",
        "recommended_action": rec.get("recommended_action") or "",
        "signal_polarity": rec.get("signal_polarity") or "NEUTRAL",
        "total_score": round(float(rec.get("total_score", 0.0)), 1),
        "priority_tier": rec.get("priority_tier") or "MEDIUM",
        "score_explanation": rec.get("score_explanation") or "",
        "why_it_matters": rec.get("why_it_matters") or "",
    }


def generate_monday_brief(
    company_name: str,
    website: str,
    industry: str,
    records: List[Dict[str, Any]],
    interview_highlights: List[Dict[str, str]] | None = None,
    period_label: str | None = None,
) -> Dict[str, Any]:
    """
    Generate the 10-section Monday Morning Executive Brief strictly from stored,
    traceable intelligence records. Never invents developments or opportunities.
    """
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    period = period_label or f"Week of {now_str}"

    serialized = [_serialize_signal(r) for r in records]
    serialized.sort(key=lambda x: x["total_score"], reverse=True)

    by_cat: Dict[str, List[Dict[str, Any]]] = {
        "CUSTOMERS": [s for s in serialized if s["category"] == "CUSTOMERS"],
        "COMPETITORS": [s for s in serialized if s["category"] == "COMPETITORS"],
        "MARKET": [s for s in serialized if s["category"] == "MARKET"],
        "INTERNAL": [s for s in serialized if s["category"] == "INTERNAL"],
    }

    opportunities = [s for s in serialized if s["signal_polarity"] == "OPPORTUNITY"]
    threats = [s for s in serialized if s["signal_polarity"] == "THREAT"]
    high_priority = [s for s in serialized if s["priority_tier"] == "HIGH"]

    if not serialized:
        exec_summary = (
            f"No meaningful intelligence developments have been collected yet for {company_name} ({industry}). "
            "Approve public sources and run a monitoring crawl or upload internal documents to populate the next briefing."
        )
    else:
        top_title = serialized[0]["title"]
        exec_summary = (
            f"During {period}, Signal Stack AI collected and ranked {len(serialized)} verified intelligence signals "
            f"for {company_name} ({industry}): {len(by_cat['CUSTOMERS'])} Customer, {len(by_cat['COMPETITORS'])} Competitor, "
            f"{len(by_cat['MARKET'])} Market, and {len(by_cat['INTERNAL'])} Internal signals. "
            f"{len(high_priority)} signals reached HIGH priority, surfacing {len(opportunities)} evidenced opportunities "
            f"and {len(threats)} risk/threat indicators. Top-ranked development: \"{top_title}\" (Score: {serialized[0]['total_score']}/100)."
        )

    top_opportunities = opportunities[:6]
    if len(top_opportunities) >= 3:
        opp_note = f"{len(top_opportunities)} evidence-backed actionable opportunities identified."
    elif len(top_opportunities) > 0:
        opp_note = (
            f"Only {len(top_opportunities)} opportunity signal(s) were supported by collected evidence "
            "(additional opportunities were not fabricated)."
        )
    else:
        opp_note = "No meaningful opportunity developments were evidenced in the collected signals during this period."

    actions: List[Dict[str, str]] = []
    seen_actions: set[str] = set()
    for item in serialized[:10]:
        act = item["recommended_action"].strip()
        if act and act.lower() not in seen_actions:
            seen_actions.add(act.lower())
            actions.append(
                {
                    "action_title": f"[{item['category']}] {act[:240]}",
                    "rationale": f"Triggered by '{item['title'][:120]}' (Score {item['total_score']}/100).",
                    "owner_area": item["category"].title(),
                    "priority": item["priority_tier"],
                    "source_url": item["direct_url"],
                }
            )
        if len(actions) >= 5:
            break

    watch_items: List[str] = []
    for cat_key, label in [
        ("CUSTOMERS", "Customer Signals & Sentiment"),
        ("COMPETITORS", "Competitor Launches & Pricing"),
        ("MARKET", "Regulatory & Market Shifts"),
        ("INTERNAL", "Internal Objections & Product Requests"),
    ]:
        if by_cat[cat_key]:
            watch_items.append(
                f"{label}: Continue tracking {len(by_cat[cat_key])} active signal thread(s), led by '{by_cat[cat_key][0]['title'][:90]}'."
            )
        else:
            watch_items.append(
                f"{label}: No developments captured yet — approve or add active sources for this pillar."
            )

    if interview_highlights:
        for qa in interview_highlights[:2]:
            if qa.get("answer_text"):
                watch_items.append(f"Leadership Focus ({qa['topic']}): {qa['answer_text'][:140]}")

    appendix: List[Dict[str, str]] = []
    seen_urls: set[str] = set()
    for s in serialized:
        if s["direct_url"] not in seen_urls:
            seen_urls.add(s["direct_url"])
            appendix.append(
                {
                    "source_name": s["original_source"],
                    "url": s["direct_url"],
                    "category": s["category"],
                    "verification_status": s["verification_status"],
                    "discovery_date": s["discovery_date"],
                }
            )

    payload = {
        "company_name": company_name,
        "website": website,
        "industry": industry,
        "period_label": period,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "sections": {
            "1_executive_summary": exec_summary,
            "2_customer_signals": by_cat["CUSTOMERS"],
            "3_competitor_intelligence": by_cat["COMPETITORS"],
            "4_market_intelligence": by_cat["MARKET"],
            "5_internal_intelligence": by_cat["INTERNAL"],
            "6_opportunities": {"note": opp_note, "items": top_opportunities},
            "7_risks_and_threats": threats[:6],
            "8_recommended_actions": actions,
            "9_watchlist": watch_items,
            "10_source_appendix": appendix,
        },
    }

    return {
        "title": f"{company_name} — Monday Morning Executive Intelligence Brief ({period})",
        "period_label": period,
        "executive_summary": exec_summary,
        "html_content": _render_brief_html(payload),
        "email_text": _render_brief_email_text(payload),
        "structured_payload": payload,
        "actions": actions,
    }


def _render_signal_list_html(items: List[Dict[str, Any]], empty_msg: str) -> str:
    if not items:
        return f"<p style='color:#94A3B8;font-style:italic;'>{escape(empty_msg)}</p>"
    blocks = []
    for item in items[:6]:
        blocks.append(
            f"<div style='border:1px solid #27272A;border-left:4px solid #8B5CF6;border-radius:8px;padding:12px;margin-bottom:10px;background:#111116;'>"
            f"<div style='font-weight:700;color:#F8FAFC;'>{escape(item['title'])} "
            f"<span style='font-size:12px;color:#A78BFA;'>({item['priority_tier']} • {item['total_score']}/100)</span></div>"
            f"<div style='font-size:12px;color:#94A3B8;margin:4px 0;'>"
            f"<b>Source:</b> <a style='color:#60A5FA;' href='{escape(item['direct_url'])}'>{escape(item['original_source'])}</a> | "
            f"<b>Published:</b> {escape(item['publication_date'])} | "
            f"<b>Discovered:</b> {escape(item['discovery_date'])} | "
            f"<b>Verification:</b> {escape(item['verification_status'])}</div>"
            f"<div style='font-size:13px;color:#E2E8F0;margin:6px 0;'><b>Evidence:</b> \"{escape(item['evidence_snippet'])}\"</div>"
            f"<div style='font-size:13px;color:#CBD5E1;'><b>Business Impact:</b> {escape(item['business_impact'])}</div>"
            f"<div style='font-size:13px;color:#34D399;margin-top:4px;'><b>Recommended Action:</b> {escape(item['recommended_action'])}</div>"
            f"</div>"
        )
    return "".join(blocks)


def _render_brief_html(payload: Dict[str, Any]) -> str:
    sec = payload["sections"]
    actions_html = (
        "<ul>"
        + "".join(
            f"<li><b>[{escape(a['priority'])}]</b> {escape(a['action_title'])} "
            f"(<a style='color:#60A5FA;' href='{escape(a['source_url'])}'>source</a>)</li>"
            for a in sec["8_recommended_actions"]
        )
        + "</ul>"
        if sec["8_recommended_actions"]
        else "<p style='color:#94A3B8;font-style:italic;'>No recommended actions generated yet due to empty signal set.</p>"
    )
    watch_html = "<ul>" + "".join(f"<li>{escape(w)}</li>" for w in sec["9_watchlist"]) + "</ul>"
    appendix_html = (
        "<ul>"
        + "".join(
            f"<li>[{escape(a['category'])}] <b>{escape(a['source_name'])}</b> — "
            f"<a style='color:#60A5FA;' href='{escape(a['url'])}'>{escape(a['url'])}</a> ({escape(a['verification_status'])})</li>"
            for a in sec["10_source_appendix"]
        )
        + "</ul>"
        if sec["10_source_appendix"]
        else "<p style='color:#94A3B8;'>No sources cited.</p>"
    )

    return f"""
    <div style="font-family:Inter,Arial,sans-serif;background:#09090B;color:#F8FAFC;padding:24px;border:1px solid #27272A;border-radius:12px;">
      <h1 style="margin:0;color:#F8FAFC;">{escape(payload['company_name'])} — Monday Morning Executive Brief</h1>
      <p style="color:#94A3B8;margin-top:4px;">{escape(payload['industry'])} | {escape(payload['period_label'])} | <a style="color:#60A5FA;" href="{escape(payload['website'])}">{escape(payload['website'])}</a></p>
      <hr style="border:none;border-top:1px solid #27272A;margin:16px 0;" />
      <h3>1. Executive Summary</h3>
      <p>{escape(sec['1_executive_summary'])}</p>
      <h3>2. Customer Signals</h3>
      {_render_signal_list_html(sec['2_customer_signals'], 'No meaningful customer developments collected in this monitoring window.')}
      <h3>3. Competitor Intelligence</h3>
      {_render_signal_list_html(sec['3_competitor_intelligence'], 'No meaningful competitor developments collected in this monitoring window.')}
      <h3>4. Market Intelligence</h3>
      {_render_signal_list_html(sec['4_market_intelligence'], 'No meaningful market or regulatory developments collected in this monitoring window.')}
      <h3>5. Internal Business Intelligence</h3>
      {_render_signal_list_html(sec['5_internal_intelligence'], 'No internal documents uploaded or analyzed during this monitoring window.')}
      <h3>6. Opportunities Identified</h3>
      <p style="color:#94A3B8;">{escape(sec['6_opportunities']['note'])}</p>
      {_render_signal_list_html(sec['6_opportunities']['items'], 'No evidenced opportunities detected.')}
      <h3>7. Risks & Threats</h3>
      {_render_signal_list_html(sec['7_risks_and_threats'], 'No active threat signals detected in this monitoring window.')}
      <h3>8. Recommended Actions for This Week</h3>
      {actions_html}
      <h3>9. What We Should Watch</h3>
      {watch_html}
      <h3>10. Source Appendix</h3>
      {appendix_html}
    </div>
    """


def _render_brief_email_text(payload: Dict[str, Any]) -> str:
    sec = payload["sections"]
    lines = [
        f"SUBJECT: {payload['company_name']} — Monday Morning Executive Brief ({payload['period_label']})",
        "=" * 72,
        "",
        "1. EXECUTIVE SUMMARY",
        sec["1_executive_summary"],
        "",
    ]

    for num, key, label in [
        (2, "2_customer_signals", "CUSTOMER SIGNALS"),
        (3, "3_competitor_intelligence", "COMPETITOR INTELLIGENCE"),
        (4, "4_market_intelligence", "MARKET INTELLIGENCE"),
        (5, "5_internal_intelligence", "INTERNAL BUSINESS INTELLIGENCE"),
    ]:
        lines.append(f"{num}. {label}")
        items = sec[key]
        if not items:
            lines.append("   - No meaningful verified developments in this category.")
        else:
            for item in items[:5]:
                lines.append(f"   * {item['title']} [{item['priority_tier']} - {item['total_score']}/100]")
                lines.append(f"     Source: {item['original_source']} ({item['direct_url']})")
                lines.append(f"     Published: {item['publication_date']} | Discovered: {item['discovery_date']}")
                lines.append(f"     Evidence: \"{item['evidence_snippet']}\"")
                lines.append(f"     Impact: {item['business_impact']}")
                lines.append(f"     Action: {item['recommended_action']}")
        lines.append("")

    lines.append("6. OPPORTUNITIES IDENTIFIED")
    lines.append(f"   Note: {sec['6_opportunities']['note']}")
    for item in sec["6_opportunities"]["items"]:
        lines.append(f"   * {item['title']} -> {item['recommended_action']} ({item['direct_url']})")
    lines.append("")

    lines.append("7. RISKS & THREATS")
    if not sec["7_risks_and_threats"]:
        lines.append("   - No active threat developments observed.")
    else:
        for item in sec["7_risks_and_threats"]:
            lines.append(f"   * {item['title']} -> {item['business_impact']} ({item['direct_url']})")
    lines.append("")

    lines.append("8. RECOMMENDED ACTIONS FOR THIS WEEK")
    if not sec["8_recommended_actions"]:
        lines.append("   - No actions generated yet.")
    else:
        for a in sec["8_recommended_actions"]:
            lines.append(f"   - [{a['priority']}] {a['action_title']} ({a['source_url']})")
    lines.append("")

    lines.append("9. WHAT WE SHOULD WATCH")
    for w in sec["9_watchlist"]:
        lines.append(f"   - {w}")
    lines.append("")

    lines.append("10. SOURCE APPENDIX")
    for s in sec["10_source_appendix"]:
        lines.append(f"   - [{s['category']}] {s['source_name']} | {s['url']} | {s['verification_status']}")

    return "\n".join(lines)
