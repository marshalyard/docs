# A first function

This page goes from a Linux machine to a function that answers an event. trainset's
[end-to-end test](https://github.com/marshalyard/trainset/blob/main/tests/end-to-end.sh) runs every command here, on
x86_64 and ARM.

You need Linux with `sudo` and systemd, and git, a C compiler and [Rust](https://rustup.rs) to build the function.

- **With your system's own Rust,** there is no `rustup`. Install your system's package for WebAssembly, which on Arch is
  `rust-wasm`, and leave out the `rustup` line.
- **If you installed trainset without `sudo`,** as its
  [README](https://github.com/marshalyard/trainset#where-everything-is) allows, leave out `sudo` before `docker`, and
  write the path of the program where it says `trainset`.

## 1. Install the platform

```sh
curl -fsSL https://github.com/marshalyard/trainset/releases/latest/download/install.sh | sh
```

If Docker is missing, it shows how it would install it, and asks. Then it starts six components:

| | What it does | Port |
|---|---|---|
| **stationmaster** | knows who may do what | 8060 |
| **goodshed** | stores the code of functions | 8070 |
| **logbook** | keeps what functions print | 8030 |
| **signalbox** | is told what should exist, and tells the others | 8050 |
| **roundhouse** | runs functions | 8090 |
| **pointsman** | receives events and hands them to functions | 8080 |

Only this machine can reach them. `sudo trainset status` shows how they are at any time.

## 2. Build a function

This one adds up an order. It is compiled to WebAssembly, so the same file runs on any machine.

```sh
git clone --quiet --depth 1 --branch v0.11.0 https://github.com/marshalyard/roundhouse
cd roundhouse/examples/order-total
rustup target add wasm32-wasip2
cargo build --release --target wasm32-wasip2
cd target/wasm32-wasip2/release
```

Its whole code is in
[one short file](https://github.com/marshalyard/roundhouse/tree/v0.11.0/examples/order-total/src).

## 3. Get yard

`yard` is how you say what should exist. It is in the image of signalbox, so there is nothing to install. This makes a
command of it, which lasts as long as your shell. It proves with your key that it is you.

```sh
yard() {
  sudo docker run --rm --network host --user "$(id -u):$(id -g)" -v "$PWD:/work:ro" -w /work \
    -v "$HOME/.config/marshalyard/operator.key:/key:ro" -e STATIONMASTER_KEY=/key \
    -e STATIONMASTER_ACCOUNT=stationmaster::account/owner \
    --entrypoint /usr/local/bin/yard ghcr.io/marshalyard/signalbox:0.12.0 "$@"
}
```

## 4. Declare the function, and what calls it

```sh
cat >shop.yaml <<'YAML'
kind: Function
tenant: default
name: order-total
runtime: wasm
code: ./order-total.wasm
---
kind: Subscription
tenant: default
name: orders
match: { type: "order.*" }
to: order-total
YAML
yard apply -f shop.yaml
```

- **Function** gives the code a name. `yard` pushes the file that `code` names to goodshed first, and what runs is
  exactly that file, even if you push another one under the same name later.
- **Subscription** says which events the function gets: here, all whose type starts with `order.`.
- `yard apply` returns once both are in place, which takes a few seconds. Nothing is restarted, and
  `/etc/marshalyard/trainset.yaml` stays as it is.

If that file of yours has `functions` for roundhouse or `destinations` for pointsman, as an earlier version of this page
had you write, those stay in use instead. Take them out and run `sudo trainset up` first.

## 5. Call it

```sh
curl http://localhost:8090/functions/order-total \
  -H "Marshalyard-Token: $(trainset token --for roundhouse)" \
  -d '{"items":[{"price":5,"quantity":2}]}'
```

It answers `{"total":10}`.

## 6. Send it an event

A shop would not call the function. It says that something happened, and does not wait for whoever is interested.
pointsman takes [CloudEvents](https://cloudevents.io), a common format for this.

```sh
curl -i http://localhost:8080/events \
  -H "Marshalyard-Token: $(trainset token --for pointsman)" -H 'Content-Type: application/json' \
  -H 'Ce-Specversion: 1.0' -H 'Ce-Id: 1' -H 'Ce-Source: /shop' -H 'Ce-Type: order.created' \
  -d '{"items":[{"price":5,"quantity":2}]}'
```

`202 Accepted` means that pointsman has stored the event. It now delivers it, and tries again if the function fails. A
moment later, roundhouse has counted two calls: yours, and the event.

```sh
curl -s http://localhost:8090/metrics | grep roundhouse_calls_total
```

## 7. See how it is

The components tell signalbox every 15 s how they are and what was used, so give it half a minute.

```sh
yard status
yard usage
yard logs function/order-total
```

`yard status` shows each component as `ready`, or says why not. `yard usage` shows what the tenant `default` used in the
last 7 days: two calls of the function, one delivery, and one event received. `yard logs` shows what the function
wrote in the last hour. This one writes nothing, so there is nothing to show until you add a `println!` to it.

## What next

- Change the function, build it, and run `yard apply` again.
- `yard get function` and `yard get subscription` show what there is. Delete a subscription before its function:
  `yard delete subscription/orders`, then `yard delete function/order-total`.
- What concerns the machine is in `/etc/marshalyard/trainset.yaml`. All settings are in the
  [example](https://github.com/marshalyard/trainset/blob/main/trainset.example.yaml), and `config` takes any of the
  component's own.
- `sudo trainset down` stops everything, and `sudo trainset remove` removes it. Your data stays, unless you add `--data`.

If something fails, `sudo trainset up` says what, and shows what the component wrote. It is always safe to run again.
