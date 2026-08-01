from datetime import datetime, timezone


class EventBus:


    def __init__(self):

        self.events = []

        self.listeners = {}



    def subscribe(
        self,
        event_name,
        callback
    ):

        if event_name not in self.listeners:

            self.listeners[event_name] = []


        self.listeners[event_name].append(
            callback
        )



    def publish(
        self,
        event_name,
        data
    ):

        event = {

            "name":
                event_name,

            "timestamp":
                datetime.now(
                    timezone.utc
                ).isoformat(),

            "data":
                data

        }


        self.events.append(
            event
        )


        for callback in self.listeners.get(
            event_name,
            []
        ):

            callback(
                data
            )


        return event



    def history(
        self
    ):

        return self.events
