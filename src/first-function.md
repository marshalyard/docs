# A first function

This page goes from a Linux machine to a function that answers an event. trainset's
[end-to-end test](https://github.com/marshalyard/trainset/blob/main/tests/end-to-end.sh) runs every command here, on
x86_64 and ARM.

You need Linux with `sudo` and systemd, and git, a C compiler and [Rust](https://rustup.rs) to build the function.

## 1. Install the platform

```sh
curl -fsSL https://github.com/marshalyard/trainset/releases/latest/download/install.sh | sh
```

If Docker is missing, it shows how it would install it, and asks. Then it starts four components:

| | What it does | Port |
|---|---|---|
| **stationmaster** | knows who may do what | 8060 |
| **goodshed** | stores the code of functions | 8070 |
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

## 3. Push it

goodshed is a registry, as for container images. [ORAS](https://oras.land) pushes any file to one, and here it runs in a
container, so there is nothing to install. `trainset token` proves that it is you.

```sh
trainset token --for goodshed | sudo docker run --rm -i --network host -v "$PWD:/workspace" \
  ghcr.io/oras-project/oras:v1.5.0 push --plain-http --username token --password-stdin \
  --artifact-type application/wasm localhost:8070/default/order-total:v1 \
  order-total.wasm:application/wasm | tee pushed
digest=$(sed -n 's/^Digest: //p' pushed)
```

The digest names exactly this file, so nobody can swap the code later without being noticed.

## 4. Say when it runs

One file says what the platform is like. This **replaces** `/etc/marshalyard/trainset.yaml`, so if you have changed yours,
add these parts to it instead.

```sh
sudo tee /etc/marshalyard/trainset.yaml <<YAML
components:
  roundhouse:
    config:
      functions:
        order-total: { runtime: wasm, component: "goodshed:8070/default/order-total@$digest" }
  pointsman:
    config:
      destinations:
        order-total: { url: "http://roundhouse:8090/functions/order-total", sign_for: roundhouse }
      routes: [{ match: { type: "order.*" }, to: [order-total] }]
YAML
sudo trainset plan
sudo trainset up
```

- **functions** gives the code a name in roundhouse.
- **destinations** says where pointsman can send events, and **routes** which ones go there: here, all whose type starts
  with `order.`.
- `plan` shows what would change, and `up` changes it. Only roundhouse and pointsman are restarted.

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

## What next

- Change the function, push it again, and put the new digest in the file.
- All settings are in the
  [example](https://github.com/marshalyard/trainset/blob/main/trainset.example.yaml), and `config` takes any of the
  component's own.
- `sudo trainset down` stops everything, and `sudo trainset remove` removes it. Your data stays, unless you add `--data`.

If something fails, `sudo trainset up` says what, and shows what the component wrote. It is always safe to run again.
