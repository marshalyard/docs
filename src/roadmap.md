# Roadmap

One component is in active development at a time. Stages are ordered, not dated.

## Stages

| Stage | Work | Done when |
|---|---|---|
| 1 | Finish pointsman | reload, metrics, clean shutdown, dead-letter limit and an image are released |
| 2 | Foundations, on paper | resource names, API conventions and the permissions model are written |
| 3 | runner | a function is deployed from a file and called over HTTP and by an event from pointsman |
| 4 | Control plane and CLI, one machine | a signed-in user deploys a function and sends it an event; an unauthorised one is refused |
| 5 | Several machines | functions keep running when a machine is lost |
| 6 | Timer, relay, gateway, UI, Kubernetes | each installs through the starter |

Each stage gets its own design before any code.

