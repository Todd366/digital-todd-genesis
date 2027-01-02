"""Central guest permissions for the Digital Todd conversation surface."""


ACTION_PERMISSIONS = {
    "public_chat": True,
    "public_library": True,
    "conversation_recall": True,
    "named_thread": True,
    "remember_todd_profile": False,
    "record_correction": False,
    "supersede_belief": False,
    "export_private_memory": False,
    "cloud_teacher": False,
    "trade_execution": False,
    "people_profiles": False,
    "sandbox_actions": False,
    "read_todd_journal": False,
    "identity_growth": False,
    "caretaker_state": False,
    "caretaker_add_work": False,
    "caretaker_control_work": False,
    "life_state": False,
}


def policy_for(is_todd):
    if is_todd:
        policy = dict(ACTION_PERMISSIONS)
        policy.update({
            "remember_todd_profile": True,
            "record_correction": True,
            "supersede_belief": True,
            "export_private_memory": True,
            "read_todd_journal": True,
            "identity_growth": True,
            "people_profiles": True,
            "caretaker_state": True,
            "caretaker_add_work": True,
            "caretaker_control_work": True,
            "life_state": True,
            "trade_execution": False,
            "cloud_teacher": False,
            "sandbox_actions": True,
        })
        return policy
    return dict(ACTION_PERMISSIONS)


def allowed(action, is_todd):
    if not isinstance(action, str):
        return False
    return bool(policy_for(is_todd).get(action, False))
