from engines.bstm_x.migration_source.bstm_x import (
    module_structure,
    module_liquidity,
    module_psych,
    module_order_flow,
    module_fvg,
    module_true_open,
    module_quarterly,
    module_risk
)


MODULES = {

    "structure":
        module_structure,

    "liquidity":
        module_liquidity,

    "psychology":
        module_psych,

    "order_flow":
        module_order_flow,

    "fvg":
        module_fvg,

    "true_open":
        module_true_open,

    "quarterly":
        module_quarterly

}
