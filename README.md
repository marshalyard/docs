# marshalyard documentation

Architecture, roadmap, designs and decision records, published as a book at
<https://marshalyard.github.io/docs/>.

To preview it, install [mdBook](https://rust-lang.github.io/mdBook/), then run:

```sh
python3 scripts/components.py   # fetches the component documents
mdbook serve --open
```

New pages must be listed in `src/SUMMARY.md`, or they are not built. Documents about one component
are edited in that component's repository; see
[ADR 5](src/adr/0005-component-documents.md).

Text is licensed under [CC BY 4.0](LICENSE).
