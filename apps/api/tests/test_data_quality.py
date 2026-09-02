from app.services.data_quality import DataQualityAuditor

def test_data_quality_auditor(db):
    auditor = DataQualityAuditor(db)
    report = auditor.audit_all()
    
    assert "quality_score_percent" in report
    assert report["quality_score_percent"] >= 90.0, "Quality score should be 90% or higher for seed data"
    assert report["critical_issues_count"] == 0, "Seed data should have 0 critical issues"
    
    markdown_report = auditor.generate_markdown_report()
    assert "Data Quality Audit Report" in markdown_report
