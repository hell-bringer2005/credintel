"""
Data Quality Auditor Engine
Validates financial correctness, provenance completeness, anomaly boundaries, and broken relationships
across all credit card database records. Generates structured Data Quality Reports.
"""

from typing import Dict, List, Any
from sqlalchemy.orm import Session

from app.models.bank import Bank, CardNetwork
from app.models.card import Card, CardVersion
from app.models.reward import RewardProgram, RewardRule, RewardExclusion
from app.models.benefit import LoungeAccessRule, Milestone
from app.models.source import Source


class DataQualityAuditor:
    def __init__(self, session: Session):
        self.session = session

    def audit_all(self) -> Dict[str, Any]:
        issues: List[Dict[str, Any]] = []
        total_checks = 0
        passed_checks = 0
        rules_total = 0
        verified_rules = 0

        versions = self.session.query(CardVersion).all()
        for v in versions:
            card = v.card
            bank = card.bank if card else None
            network = card.network if card else None

            # Check 1: Mandatory Card Parent Reference
            total_checks += 1
            if not card or not bank or not network:
                issues.append({
                    "severity": "CRITICAL",
                    "entity": "CardVersion",
                    "id": v.id,
                    "issue": f"Broken relationship: Card {v.card_id} or Bank/Network missing."
                })
            else:
                passed_checks += 1

            # Check 2: Fee Anomaly Validation
            total_checks += 1
            if v.joining_fee < 0 or v.annual_fee < 0 or v.renewal_fee < 0:
                issues.append({
                    "severity": "CRITICAL",
                    "entity": "CardVersion",
                    "id": v.id,
                    "issue": f"Negative fee detected: joining={v.joining_fee}, annual={v.annual_fee}"
                })
            else:
                passed_checks += 1

            # Check 3: Forex Markup Sanity Check (Expected 0% - 4.5%)
            total_checks += 1
            if v.forex_markup_percent < 0 or v.forex_markup_percent > 5.0:
                issues.append({
                    "severity": "IMPORTANT",
                    "entity": "CardVersion",
                    "id": v.id,
                    "issue": "Unknown forex markup" if v.forex_markup_percent < 0 else f"Anomalous forex markup: {v.forex_markup_percent}%"
                })
            else:
                passed_checks += 1

            # Check 4: Reward Program Presence
            total_checks += 1
            rp = v.reward_program
            if not rp:
                issues.append({
                    "severity": "CRITICAL",
                    "entity": "CardVersion",
                    "id": v.id,
                    "issue": f"Card version {v.version_name} has no reward program attached."
                })
            else:
                passed_checks += 1
                # Check 5: Reward Rate Sanity
                for r in rp.rules:
                    rules_total += 1
                    total_checks += 1
                    if r.point_rate_percent < 0 or r.point_rate_percent > 33.0:
                        issues.append({
                            "severity": "CRITICAL",
                            "entity": "RewardRule",
                            "id": r.id,
                            "issue": f"Unrealistic reward rate: {r.point_rate_percent}% on category {r.category}"
                        })
                    else:
                        passed_checks += 1

                    # Check 6: Provenance Verification Status
                    total_checks += 1
                    if not r.source_id:
                        issues.append({
                            "severity": "IMPORTANT",
                            "entity": "RewardRule",
                            "id": r.id,
                            "issue": f"Missing provenance source for rule {r.rule_type}:{r.category}"
                        })
                    else:
                        source = self.session.get(Source, r.source_id)
                        if source:
                            passed_checks += 1
                        if source and source.verification_status == "HUMAN_VERIFIED":
                            verified_rules += 1
                        else:
                            issues.append({
                                "severity": "INFO",
                                "entity": "RewardRule",
                                "id": r.id,
                                "issue": f"Rule relies on unverified source '{source.name if source else 'missing'}'"
                            })

        quality_score = round((passed_checks / total_checks) * 100, 2) if total_checks > 0 else 0.0

        return {
            "total_checks_evaluated": total_checks,
            "checks_passed": passed_checks,
            "quality_score_percent": quality_score,
            "issuer_verification_coverage_percent": round(100 * verified_rules / rules_total, 2) if rules_total else 0,
            "verified_reward_rules": verified_rules,
            "reward_rules_count": rules_total,
            "total_issues_found": len(issues),
            "critical_issues_count": sum(1 for i in issues if i["severity"] == "CRITICAL"),
            "important_issues_count": sum(1 for i in issues if i["severity"] == "IMPORTANT"),
            "info_issues_count": sum(1 for i in issues if i["severity"] == "INFO"),
            "issues": issues
        }

    def generate_markdown_report(self) -> str:
        res = self.audit_all()
        md = [
            "# Data Quality Audit Report — Indian Credit Card Platform",
            f"**Structural Quality Score**: `{res['quality_score_percent']}%`",
            f"**Total Checks Evaluated**: {res['total_checks_evaluated']}",
            f"**Passed Checks**: {res['checks_passed']}",
            f"**Total Issues**: {res['total_issues_found']} (Critical: {res['critical_issues_count']}, Important: {res['important_issues_count']}, Info: {res['info_issues_count']})",
            "",
            "## Detected Data Quality Issues",
        ]
        if not res["issues"]:
            md.append("🎉 **Zero Data Quality Issues Found! Structural checks passed; this does not establish current issuer accuracy.**")
        else:
            md.append("| Severity | Entity | Issue Description |")
            md.append("|---|---|---|")
            for i in res["issues"]:
                md.append(f"| `{i['severity']}` | `{i['entity']}` | {i['issue']} |")

        return "\n".join(md)
