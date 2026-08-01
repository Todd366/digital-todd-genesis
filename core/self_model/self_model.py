from core.self_model.identity import Identity
from core.self_model.capability_state import CapabilityState
from core.self_model.priority_engine import PriorityEngine



class SelfModel:


    def __init__(self):

        self.identity = Identity()

        self.capabilities = CapabilityState()

        self.priorities = PriorityEngine()



    def describe(self):

        return {

            "identity":
                self.identity.get(),

            "capabilities":
                self.capabilities.get(),

            "priorities":
                self.priorities.get()

        }
