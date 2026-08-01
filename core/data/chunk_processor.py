class ChunkProcessor:


    def __init__(
        self,
        chunk_size=2000
    ):

        self.chunk_size = chunk_size


    def split(
        self,
        data
    ):

        chunks = []

        current = ""

        for item in data:

            current += item

            if len(current) >= self.chunk_size:

                chunks.append(
                    current
                )

                current = ""


        if current:

            chunks.append(
                current
            )


        return chunks
