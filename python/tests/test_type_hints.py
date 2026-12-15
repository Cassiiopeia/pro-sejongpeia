from typing import get_type_hints

import sejongpeia
from sejongpeia.auth.client import SejongAuthClient


def test_fetch_sis_business_periods_type_hints_match_client():
    assert get_type_hints(sejongpeia.fetch_sis_business_periods) == get_type_hints(
        SejongAuthClient.fetch_sis_business_periods
    )
