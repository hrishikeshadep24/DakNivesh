"""
Calculator Registry and Exports across all 27 canonical schemes.
Strictly maps each canonical scheme to its authoritative calculator.
PO_MSSC is strictly excluded from canonical production.
"""
from typing import Dict
from src.dak_nivesh.financial_engine.calculators.base import BaseSchemeCalculator
from src.dak_nivesh.financial_engine.calculators.ssa import SSACalculator
from src.dak_nivesh.financial_engine.calculators.nsc import NSCCalculator
from src.dak_nivesh.financial_engine.calculators.savings_account import SavingsAccountCalculator
from src.dak_nivesh.financial_engine.calculators.ppf import PPFCalculator
from src.dak_nivesh.financial_engine.calculators.time_deposit import TimeDepositCalculator
from src.dak_nivesh.financial_engine.calculators.regular_income import RegularIncomeCalculator
from src.dak_nivesh.financial_engine.calculators.kvp import KVPCalculator
from src.dak_nivesh.financial_engine.calculators.recurring_deposit import RDCalculator
from src.dak_nivesh.financial_engine.calculators.informational import InformationalBenefitCalculator

CALCULATOR_REGISTRY: Dict[str, BaseSchemeCalculator] = {
    # 1. Post Office Savings Account (1)
    "PO_SB": SavingsAccountCalculator(),

    # 2. Time Deposits (4)
    "PO_TD_1YR": TimeDepositCalculator(1),
    "PO_TD_2YR": TimeDepositCalculator(2),
    "PO_TD_3YR": TimeDepositCalculator(3),
    "PO_TD_5YR": TimeDepositCalculator(5),
    "PO_TD_1Y": TimeDepositCalculator(1),
    "PO_TD_2Y": TimeDepositCalculator(2),
    "PO_TD_3Y": TimeDepositCalculator(3),
    "PO_TD_5Y": TimeDepositCalculator(5),

    # 3. Recurring Deposit (1)
    "PO_RD": RDCalculator(),

    # 4. Periodic Income Schemes (2)
    "PO_MIS": RegularIncomeCalculator(),
    "PO_SCSS": RegularIncomeCalculator(),

    # 5. Long-term / Growth Certificates (4)
    "PO_PPF": PPFCalculator(),
    "PO_SSA": SSACalculator(),
    "PO_NSC": NSCCalculator(),
    "PO_NSC_VIII": NSCCalculator(),
    "PO_KVP": KVPCalculator(),

    # 6. Postal Life Insurance (6)
    "PLI_SURAKSHA": InformationalBenefitCalculator(),
    "PLI_SUVIDHA": InformationalBenefitCalculator(),
    "PLI_SANTOSH": InformationalBenefitCalculator(),
    "PLI_SUMANGAL": InformationalBenefitCalculator(),
    "PLI_YUGAL_SURAKSHA": InformationalBenefitCalculator(),
    "PLI_BAL_JEEVAN_BIMA": InformationalBenefitCalculator(),

    # 7. Rural Postal Life Insurance (6)
    "RPLI_GRAM_SURAKSHA": InformationalBenefitCalculator(),
    "RPLI_GRAM_SUVIDHA": InformationalBenefitCalculator(),
    "RPLI_GRAM_SANTOSH": InformationalBenefitCalculator(),
    "RPLI_GRAM_SUMANGAL": InformationalBenefitCalculator(),
    "RPLI_GRAM_PRIYA": InformationalBenefitCalculator(),
    "RPLI_BAL_JEEVAN_BIMA": InformationalBenefitCalculator(),

    # 8. Social Security & Pension Schemes (3)
    "SOC_SEC_PMJJBY": InformationalBenefitCalculator(),
    "SOC_SEC_PMSBY": InformationalBenefitCalculator(),
    "SOC_SEC_APY": InformationalBenefitCalculator(),
}
