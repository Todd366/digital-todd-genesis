from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

from core.cognition.cognitive_workspace import CognitiveWorkspace


class CognitiveBroadcast:
    """
    Digital Todd Cognitive Broadcast Bus

    Purpose:
    - Receive a cognitive event
    - Notify connected modules
    - Collect observations
    - Never modify module internals
    - Never replace reasoning engines

    The bus is a communication layer only.
    """

    def __init__(self):

        self.listeners: Dict[str, Any] = {}

        self.history: List[Dict[str, Any]] = []


    def register(
        self,
        name: str,
        module: Any
    ):

        self.listeners[name] = module


    def broadcast(
        self,
        message: str,
        context: Dict[str, Any] | None = None
    ):

        workspace = CognitiveWorkspace(
            message
        )

        event = {

            "workspace": workspace,

            "timestamp":
                datetime.now(
                    timezone.utc
                ).isoformat(),

            "message":
                message,

            "context":
                context or {},

            "modules":
                [],

            "responses":
                {},
        }


        for name, module in self.listeners.items():

            event["modules"].append(name)

            try:

                if hasattr(module, "observe"):

                    result = module.observe(
                        message,
                        context
                    )

                elif hasattr(module, "process"):

                    result = module.process(
                        message
                    )

                elif hasattr(module, "evaluate"):

                    result = module.evaluate()

                else:

                    result = "connected"


                event["responses"][name] = result


                workspace.add_module_output(
                    name,
                    result
                )


            except Exception as e:

                error = {
                    "error": str(e)
                }

                event["responses"][name] = error

                workspace.add_module_output(
                    name,
                    error
                )


        event["workspace_data"] = (
            workspace.build_model_context()
        )

        self.history.append(event)

        return event


    def status(self):

        return {

            "connected_modules":
                list(
                    self.listeners.keys()
                ),

            "events":
                len(self.history),
        }
