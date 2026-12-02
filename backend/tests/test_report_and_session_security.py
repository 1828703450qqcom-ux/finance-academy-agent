import asyncio
import io
import os
import sys

import pytest
from fastapi import HTTPException, UploadFile

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from routers.empirical import result_to_latex, upload_data
from routers.file_analysis import analyze_file
from routers.finance_report import (
    CompareRequest,
    GenerateReportRequest,
    compare_companies,
    generate_finance_report,
    get_company_info,
    get_financial_data,
)


def test_finance_report_rejects_traversal_and_filter_injection():
    for bad_code in ("../../evil", '000001") or (1=1'):
        with pytest.raises(HTTPException) as exc_report:
            asyncio.run(generate_finance_report(GenerateReportRequest(stock_code=bad_code)))
        assert exc_report.value.status_code == 400

        with pytest.raises(HTTPException) as exc_data:
            asyncio.run(get_financial_data(bad_code, market="A"))
        assert exc_data.value.status_code == 400

        with pytest.raises(HTTPException) as exc_info:
            asyncio.run(get_company_info(bad_code, market="A"))
        assert exc_info.value.status_code == 400

        with pytest.raises(HTTPException) as exc_cmp:
            asyncio.run(compare_companies(CompareRequest(stock_codes=["600519", bad_code])))
        assert exc_cmp.value.status_code == 400


def test_analyze_file_rejects_invalid_session_and_cross_session_access():
    with pytest.raises(HTTPException) as exc_bad_session:
        asyncio.run(analyze_file(session_id="../bad", filename="data.csv"))
    assert exc_bad_session.value.status_code == 400

    with pytest.raises(HTTPException) as exc_cross_session:
        asyncio.run(analyze_file(session_id="my_session", filename="other_session_data.csv"))
    assert exc_cross_session.value.status_code == 403


def test_upload_data_rejects_missing_filename():
    for filename in (None, ""):
        upload = UploadFile(file=io.BytesIO(b"a,b\n1,2\n"), filename=filename)
        with pytest.raises(HTTPException) as exc_upload:
            asyncio.run(upload_data(file=upload))
        assert exc_upload.value.status_code == 400


def test_result_to_latex_escapes_special_characters():
    latex = result_to_latex(
        {
            "model_type": "OLS_v1 & 100% $x #2",
            "coefficients": {
                "firm_id_1 & 50% $a #1": {
                    "coef": 1.2345,
                    "std_err": 0.1,
                    "t_stat": 12.345,
                    "p_value": 0.001,
                }
            },
            "r_squared": 0.85,
            "adj_r_squared": 0.84,
            "n_obs": 100,
        }
    )

    assert r"firm\_id\_1 \& 50\% \$a \#1 &" in latex
    assert r"\caption{OLS\_v1 \& 100\% \$x \#2回归结果}" in latex
    assert r"OLS\_V1 \& 100\% \$X \#2" in latex
    assert "firm_id_1 & 50%" not in latex
    assert "OLS_v1 & 100%" not in latex
