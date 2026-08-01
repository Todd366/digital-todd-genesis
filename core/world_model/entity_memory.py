class EntityMemory:


    def __init__(self):

        self.entities = {}



    def update(
        self,
        name,
        information
    ):

        self.entities[name] = information



    def get(
        self
    ):

        return self.entities
