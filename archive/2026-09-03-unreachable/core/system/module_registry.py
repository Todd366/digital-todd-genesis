class ModuleRegistry:


    def __init__(self):

        self.modules = {}



    def register(
        self,
        name,
        module
    ):

        self.modules[name] = module



    def get(
        self,
        name
    ):

        return self.modules.get(
            name
        )



    def list_modules(
        self
    ):

        return list(
            self.modules.keys()
        )



    def status(
        self
    ):

        result = {}

        for name, module in self.modules.items():

            result[name] = {

                "loaded":
                    True,

                "type":
                    module.__class__.__name__

            }

        return result
