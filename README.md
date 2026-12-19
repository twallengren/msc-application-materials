# MSc application materials

Technical case studies in numerical analysis, cryptography and distributed systems, supporting an MSc application. The landing page is at **https://twallengren.github.io/msc-application-materials/** (source in [`docs/`](docs/index.html)).

- **[A 24× faster IRR solver](projects/irr-java/README.md):** two IRR solvers in Java 21, a historical one and an optimised one, and the eleven cumulative changes that connect them, with correctness tests, retained JMH measurements and a [report](projects/irr-java/report/report.pdf) that states each change as an equation with its measured effect.
- **[Concordia](https://twallengren.github.io/msc-application-materials/#concordia):** an experimental protocol for verifying a vote without identifying the voter, using blind credentials, zero-knowledge membership proofs and topic-specific nullifiers, with an optional 2-of-3 trustee reveal. The cryptographic core is in Rust, compiled to WebAssembly. It has not been externally reviewed; the source, demo, report and threat model are not yet public.

Further case studies will be added as they are completed.

## Open in IntelliJ IDEA

Open the repository's **`pom.xml` as a Maven project**, using JDK 21. The root Maven reactor imports the IRR parent plus `irr-core` and `irr-benchmarks`, including `src/main/java`, `src/test/java`, dependencies, and generated benchmark sources. If the folder is already open, right-click the root `pom.xml` and choose **Add as Maven Project**, then **Reload All Maven Projects** in the Maven tool window and let indexing finish. Merely assigning a JDK to a plain module does not import Maven source roots or dependencies. See [JetBrains' Maven import instructions](https://www.jetbrains.com/help/idea/import-project-or-module-wizard.html).

```sh
./mvnw clean verify
./mvnw -f projects/irr-java/pom.xml spotless:apply
```

The build checks Java formatting with pinned Spotless and google-java-format versions. `.editorconfig` provides consistent editor indentation; IntelliJ's local `.idea` state is not shared through Git. The project can also be opened directly through `projects/irr-java/pom.xml`.
