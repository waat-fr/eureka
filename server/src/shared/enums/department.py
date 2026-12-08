"""The company departments, named once for the whole application."""

from enum import StrEnum


class Department(StrEnum):
    """Company department a teammate belongs to."""

    FINANCE_ADMIN = "finance_admin"
    LANDLORDS = "landlords"
    CONDOMINIUM = "condominium"
    CUSTOMER_SERVICE = "customer_service"
    OPERATIONS = "operations"
    INFORMATION_SYSTEMS = "information_systems"
    HUMAN_RESOURCES = "human_resources"
    MARKETING_COMMUNICATION_CSR = "marketing_communication_csr"
    COMMERCIAL_REAL_ESTATE = "commercial_real_estate"
    OTHER = "other"
