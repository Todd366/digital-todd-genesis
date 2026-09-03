class CapabilityRouter:


    def __init__(self):

        self.capabilities = {}



    def register(
        self,
        name,
        module,
        keywords
    ):

        self.capabilities[name] = {

            "module":
                module,

            "keywords":
                keywords

        }



    def route(
        self,
        request
    ):

        text = str(
            request
        ).lower()


        matches = []


        for name, item in self.capabilities.items():

            for keyword in item["keywords"]:

                if keyword in text:

                    matches.append(
                        name
                    )

                    break


        return matches



    def execute(
        self,
        request
    ):

        targets = self.route(
            request
        )


        results = {}


        for name in targets:

            module = self.capabilities[name]["module"]


            if hasattr(
                module,
                "analyse"
            ):

                results[name] = module.analyse()


        return results
