from datetime import datetime, timezone

from core.system.module_registry import ModuleRegistry
from core.system.event_bus import EventBus



class SystemManager:


    def __init__(self):

        self.registry = ModuleRegistry()

        self.events = EventBus()

        self.state = {

            "system":
                "Digital Todd",

            "version":
                "Genesis",

            "status":
                "booting",

            "started":
                datetime.now(
                    timezone.utc
                ).isoformat()

        }



    def register_module(
        self,
        name,
        module
    ):

        self.registry.register(
            name,
            module
        )


        self.events.publish(
            "module_loaded",
            {
                "module":
                    name
            }
        )



    def boot(
        self
    ):

        self.state["status"] = "online"


        self.events.publish(
            "system_online",
            self.state
        )


        return self.state



    def diagnostics(
        self
    ):

        return {

            "state":
                self.state,

            "modules":
                self.registry.status(),

            "events":
                len(
                    self.events.history()
                )

        }
