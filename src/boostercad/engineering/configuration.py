from boostercad.core import config
from boostercad.core.models import Configuration


def select_configuration(suction_dn: int, delivery_dn: int) -> Configuration:
    """Small only if BOTH pump connections are <= DN65; otherwise Large."""
    limit = config.SMALL_CONFIG_MAX_DN
    return Configuration.SMALL if (suction_dn <= limit and delivery_dn <= limit) \
        else Configuration.LARGE
