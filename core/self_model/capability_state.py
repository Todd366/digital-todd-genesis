class CapabilityState:


    def __init__(self):

        self.capabilities = {}



    def update(
        self,
        name,
        score
    ):

        self.capabilities[name] = score



    def get(self):

        return self.capabilities
