"""Adaptive 10-question AI interview generator anchored to company research."""

from __future__ import annotations

from typing import Any, Dict, List

from backend.app.services.ai_provider import AIProvider

INTERVIEW_TOPICS = [
    ("Primary Revenue Streams", "Which specific products, commissions, or subscriptions generate the majority of revenue today?"),
    ("Highest-Value Customers", "Which customer segment delivers the highest lifetime value or strategic margin?"),
    ("Customer Problems", "What are the top recurring pain points or bottlenecks prospects face before choosing your company?"),
    ("Competitive Advantages", "Why do winning customers pick your solution over alternatives, and where is that edge hardest to copy?"),
    ("Competitors & Substitutes", "Which direct competitors or DIY substitutes show up most frequently in lost deals?"),
    ("Market Changes", "What recent demand, technology, or buyer-behavior shifts are changing your market right now?"),
    ("Business Risks", "What regulatory, operational, pricing, or platform-dependency risks could hurt growth over the next 12 months?"),
    ("Growth Priorities", "What are your top 2-3 strategic expansion or product priorities for the next two quarters?"),
    ("Internal Business Information", "What internal sales objections, CRM patterns, or support tickets should be analyzed alongside public signals?"),
    ("Executive Intelligence Decisions", "Which concrete weekly leadership decisions should the Monday Morning Brief help inform?"),
]


def generate_initial_interview_questions(
    company_name: str,
    industry: str,
    business_model: str,
    products_services: List[str],
    target_customers: List[str],
    competitors: List[str],
) -> List[Dict[str, Any]]:
    """
    Generate exactly 10 tailored questions specific to the researched company across
    all 10 strategic intelligence dimensions.
    """
    ai = AIProvider()
    prod_str = ", ".join(products_services[:3]) if products_services else f"{industry} offerings"
    cust_str = ", ".join(target_customers[:2]) if target_customers else "core customers"
    comp_str = ", ".join(competitors[:3]) if competitors else f"leading {industry} alternatives"

    if ai.is_llm_configured:
        sys_prompt = (
            "Generate exactly 10 company-specific strategic interview questions covering: "
            "1. Primary revenue streams, 2. Highest-value customers, 3. Customer problems, "
            "4. Competitive advantages, 5. Competitors and substitutes, 6. Market changes, "
            "7. Business risks, 8. Growth priorities, 9. Internal business information, "
            "10. Decisions leadership wants intelligence about. "
            "Return JSON: {\"questions\": [{\"question_order\": 1, \"topic\": \"...\", \"question_text\": \"...\", \"rationale\": \"...\"}]}."
        )
        usr_prompt = (
            f"Company: {company_name}\nIndustry: {industry}\nBusiness Model: {business_model}\n"
            f"Offerings: {prod_str}\nCustomers: {cust_str}\nDiscovered Competitors: {comp_str}"
        )
        res = ai.generate_json(sys_prompt, usr_prompt)
        if res and isinstance(res.get("questions"), list) and len(res["questions"]) == 10:
            cleaned = []
            for idx, q in enumerate(res["questions"], start=1):
                cleaned.append(
                    {
                        "question_order": idx,
                        "topic": str(q.get("topic") or INTERVIEW_TOPICS[idx - 1][0]),
                        "question_text": str(q.get("question_text")),
                        "rationale": str(q.get("rationale") or "Tailored from company research."),
                        "is_followup": False,
                    }
                )
            return cleaned

    dynamic_questions = [
        {
            "question_order": 1,
            "topic": "Primary Revenue Streams",
            "question_text": (
                f"For {company_name} in {industry}, which offering among ({prod_str}) drives most of your recurring revenue "
                f"or transaction fees—and how is pricing structured?"
            ),
            "rationale": f"Validates revenue assumptions inferred from {company_name}'s public positioning.",
        },
        {
            "question_order": 2,
            "topic": "Highest-Value Customers",
            "question_text": (
                f"Among {cust_str}, which sub-segment generates the highest net margin, fastest conversion, or strongest retention for {company_name}?"
            ),
            "rationale": "Focuses Customer Signal discovery on the highest-ROI buyer persona.",
        },
        {
            "question_order": 3,
            "topic": "Customer Problems",
            "question_text": (
                f"What specific frustration or unmet need causes {cust_str} to seek out {company_name} instead of sticking with status-quo options?"
            ),
            "rationale": "Guides community and review monitoring toward recurring buyer pain points.",
        },
        {
            "question_order": 4,
            "topic": "Competitive Advantages",
            "question_text": (
                f"When {company_name} wins against {comp_str}, what capability, trust signal, or distribution moat makes the decisive difference?"
            ),
            "rationale": "Identifies differentiators to track against competitor moves.",
        },
        {
            "question_order": 5,
            "topic": "Competitors & Substitutes",
            "question_text": (
                f"Beyond {comp_str}, which direct rivals or indirect substitutes most often compete for the same budget or user attention?"
            ),
            "rationale": "Refines the Competitor Signal Stack beyond initial search results.",
        },
        {
            "question_order": 6,
            "topic": "Market Changes",
            "question_text": (
                f"Which recent trend in {industry} (buyer behavior, AI tooling, pricing pressure, or channel costs) is shifting how {company_name} acquires users?"
            ),
            "rationale": "Calibrates Market Signal keywords and trend urgency weights.",
        },
        {
            "question_order": 7,
            "topic": "Business Risks",
            "question_text": (
                f"What regulatory rule, partner dependency, or operational bottleneck poses the biggest downside risk to {company_name} this year?"
            ),
            "rationale": "Ensures threat detection covers company-specific vulnerabilities.",
        },
        {
            "question_order": 8,
            "topic": "Growth Priorities",
            "question_text": (
                f"Over the next 6 months, what are {company_name}'s top expansion goals (new geographies, new segments, or new product lines)?"
            ),
            "rationale": "Aligns Opportunity ranking with leadership's near-term roadmap.",
        },
        {
            "question_order": 9,
            "topic": "Internal Business Information",
            "question_text": (
                f"What internal datasets (CRM lost-deal notes, support tickets, onboarding drop-offs, or partner feedback) would best complement public intelligence for {company_name}?"
            ),
            "rationale": "Defines priority uploads for the Internal Intelligence stack.",
        },
        {
            "question_order": 10,
            "topic": "Executive Intelligence Decisions",
            "question_text": (
                f"If you open {company_name}'s Monday Morning Brief every week, what 2-3 recurring decisions should its insights directly support?"
            ),
            "rationale": "Tailors brief action recommendations to executive decision workflows.",
        },
    ]
    for q in dynamic_questions:
        q["is_followup"] = False
    return dynamic_questions


def generate_adaptive_followup(
    company_name: str,
    industry: str,
    answered_qa: List[Dict[str, str]],
    existing_questions: List[str],
) -> Dict[str, Any]:
    """Generate one non-duplicate adaptive follow-up question referencing previous answers."""
    if not answered_qa:
        return {}

    last_item = answered_qa[-1]
    last_topic = last_item.get("topic", "Strategy")
    last_answer = last_item.get("answer_text", "").strip()
    if not last_answer:
        return {}

    ai = AIProvider()
    if ai.is_llm_configured:
        sys_prompt = (
            "Generate ONE concise, insightful follow-up interview question based on the user's previous answer. "
            "Do NOT repeat any existing question. Return JSON: {\"topic\": \"...\", \"question_text\": \"...\", \"rationale\": \"...\"}."
        )
        usr_prompt = (
            f"Company: {company_name} ({industry})\nLast Topic: {last_topic}\n"
            f"Previous Answer: {last_answer}\nExisting Questions: {existing_questions}"
        )
        res = ai.generate_json(sys_prompt, usr_prompt)
        if res and res.get("question_text"):
            q_text = str(res["question_text"]).strip()
            if q_text.lower() not in {e.lower() for e in existing_questions}:
                return {
                    "topic": f"Follow-up: {res.get('topic', last_topic)}",
                    "question_text": q_text,
                    "rationale": str(res.get("rationale") or "Adaptive follow-up from previous answer."),
                    "is_followup": True,
                }

    excerpt = last_answer[:90].rstrip(".")
    candidate_text = (
        f"You mentioned \"{excerpt}\" regarding {last_topic}—what measurable KPI or early warning signal "
        f"should {company_name} monitor weekly to act on that faster than competitors?"
    )
    if candidate_text.lower() in {e.lower() for e in existing_questions}:
        return {}
    return {
        "topic": f"Follow-up: {last_topic}",
        "question_text": candidate_text,
        "rationale": f"Adaptive deep-dive triggered by your answer on {last_topic}.",
        "is_followup": True,
    }
