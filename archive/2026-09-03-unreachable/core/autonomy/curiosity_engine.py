class CuriosityEngine:


    def __init__(self):

        self.questions = []



    def inspect(
        self,
        knowledge,
        capabilities
    ):

        gaps = []


        if not knowledge:

            gaps.append(
                "Acquire more knowledge"
            )


        if not capabilities:

            gaps.append(
                "Develop capability awareness"
            )


        self.questions = gaps


        return gaps



    def get_questions(
        self
    ):

        return self.questions
