This article was written by [Algebraity (Harrison Lemley)](https://algebraity.moe/) on January 1st, 2027, and is available at [opentanuki.com/manifesto](https://opentanuki.com/manifesto). 100% of the prose in this article was written by a human, and the views expressed within it are solely my own and not necessarily of any institution with which I am associated. The entire text of this article is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

---

# The Open TANUKI manifesto

Since the dawn of civilization, humanity has advanced by the expansion of its scientific and technological capacity. Our understanding of the world and of ourselves has enabled us to develop the frameworks necessary to understand and evaluate the problems faced by individuals and the entire species, and our ability to apply that understanding in the form of new technology has allowed us to continuously develop progressively better solutions to them. Underlying the advances in science and technology which have propelled our species is one field which has made itself ubiquitous as the symbol of general utility and universal applicability: mathematics, the science of measure.

The breadth and potency of human science and technology would be impossible were it not for the depth and maturity of human mathematics. In order to accurately identify patterns in the world around us ranging from the timing of the seasons, to the architectural techniques of antiquity, to the physics behind modern electronics, we had to expand our ability to quantify their properties and perform computations with them. The first obstacle to civilization which had to be overcome was the limited nature of the human brain: a person can only hold so much information in his or her mind at a time, and perception can only measure the world with a coarse degree of precision [\[1\]](#ref-1). These limitations have been combated with the development of conceptual tools that allow us to measure the world around us with arbitrary precision—number systems, counting, and the invention of the unit—and physical technologies which allowed us to externalize our thinking and make the hardest parts of computation easier for us—symbolic equations, writing, the abacus and other primitive calculation devices [\[2\]](#ref-2).

The development of computational tools slowly brought advanced mathematics into the scope of the human mind over the course of millennia, but it did not reach its full potential until the beginning of the 20th century with the advent of general computation [\[3\]](#ref-3). The introduction of the Turing machine and electronic computers began a revolution which allowed computation to be externalized and automated to an arbitrary extent, and in the 21st century, we have reached a point at which computation itself is essentially free: a calculation which would have taken human mathematicians days a century ago can now be run in microseconds on a modern smartphone. There is of course a practical limit to what can be computed, as arbitrarily long schedules can be created, and human thought is still required to decide what is worth computing and what the result means, and while the problem of performing arithmetic efficiently in principle is solved, there is still value in optimizing specific implementations and discovering better algorithms to bring large computations within the reach of our technology. Nonetheless, it holds that computation itself has been solved in the sense that any algorithm can be computed in principle within physical limits, marking humanity’s complete mastery of computation.

Despite the level of mastery which humanity has achieved over arithmetic and the computations of the sciences and technology, until very recently mathematical reasoning itself has remained entirely manual. Even as recently as last year, the process of establishing a conjecture, proving a lemma, or developing a mathematical theory was just as dependent on human labor as it was five centuries ago, and the form of and method of evaluating mathematical work has hardly changed. An artifact of mathematical reasoning is a full-length hand-written paper, and the standard of verification is having a work read and approved of by an expert or a team of experts, as has been the case for centuries or even longer [\[4\]](#ref-4). Thus, while the computational revolution of the 20th century has brought arbitrary computation within the reach of the human mind by allowing it to be almost completely externalized and automated, it has effectively done nothing to change the way that theoretical mathematics is developed, even if a small constant speedup has been achieved through the democratization of information via the internet and electronic media and similar advancements. The inability to externalize and automate mathematical reasoning itself has remained the last major bottleneck for mathematics, and thus for scientific and technological progress and for civilization itself.

The year 2026 is when that began to change. The introduction of powerful artificial intelligence capable of making major progress on the hardest mathematical problems has allowed mathematical reasoning itself to be done by a computer, liberating theoretical mathematics from its linear correspondence with human labor hours [\[5\]](#ref-5). Even major outstanding problems that have eluded human mathematicians for decades to centuries—the Riemann Hypothesis [\[6\]](#ref-6), the Sum–Product Conjecture [\[7\]](#ref-7), the Kakeya Conjecture [\[8\]](#ref-8), 4D Poincaré [\[9\]](#ref-9), etc.–have fallen one after another with the aid of artificial intelligence models.

Verification, too, has seen such a revolution. Instead of waiting months to years to receive the verdict of a team of human experts and attain a level of verification still susceptible to the fallibility of the human mind, a machine-checked proof can be produced by a team of AI agents and verified by a computer using proof-assistant technology like [Lean 4](https://lean-lang.org/) [\[10\]](#ref-10) with little-to-no human labor required. The resulting definitions and theorem statements can be read by a human and verified to match the desired result in an afternoon [\[5\]](#ref-5) [\[9\]](#ref-9). Indeed, just as easily as mathematical results can be produced by a machine via the use of artificial intelligence, so too can they be verified by a computer using this technology.

The ultimate result of these advancements is that mathematical reasoning is no longer the bottleneck it was at the beginning of the 21st century. What humanity achieved through the computational revolution, the expansion of the human mind and its intellectual capacity by the externalization and automation of the mathematical process, has been achieved once again, this time for abstract mathematical reasoning itself. The combination of AI and computer proof-checking has effectively removed the linear dependence on human labor from the realm of mathematical proof and freed humanity from the shackles of this central inefficiency. Artificial intelligence and machine verification have limits analogous to those of computation itself, as some proofs are still very difficult and their significance and semantic validity must be established by humans independently, but these caveats are on a much smaller scale compared to the advantages that come from the decoupling of proof from human labor itself.

Despite the incredible rate at which these advances have occurred, mathematical infrastructure is still stuck in the dark ages. The standard unit of mathematics is still a full-length, hand-written paper, and the standard of verification is still human peer-review and journal publication. The immense mathematical ability of artificial intelligence systems has resulted in a huge influx of new results, each one of which deserves to be taken seriously and given its place in the mathematical canon, but there has been no matching advancement in the infrastructure supporting mathematics to accommodate them. Traditional journals are overwhelmed [\[11\]](#ref-11) with hundreds of times more submissions than they can reasonably process and review, and even before this, wait times for publication were months to years on average [\[12\]](#ref-12) [\[13\]](#ref-13), with the resulting verified publication having a high rate of still containing errors despite peer review [\[14\]](#ref-14) [\[15\]](#ref-15) [\[4\]](#ref-4). What is needed is a transition from the archaic model of formal peer review and journal publication to one which can not only accommodate, but also make the most of the AI revolution.

<a id="principles"></a>

I believe that, in order to achieve this goal, the infrastructure which replaces the existing system must adhere to five core principles:

**1. Verifiability:** The verification of a mathematical result must be automatic and reliable, performed by a machine in a way that depends on deterministic code and simple logic, rather than dependent on institutional approval or potentially flawed human judgement.

**2. Accessibility and openness:** The ability to access and study, reproduce, and build upon mathematical knowledge should be libre and gratis for all, and information should not be locked away behind a paywall or the requirement of institutional affiliation.

**3. Navigability:** Researchers must be able to understand the current state of knowledge very easily, being able to see it displayed on a dashboard and found via search, rather than having to sift through decades to centuries of papers to find a result.

**4. Extensibility:** Research infrastructure should be built around collaboration and welcome new ideas, and anyone should be able to contribute if they wish.

**5. Applicability:** Discoveries should not sit on a shelf for decades with no one using them; they should be ready to be applied by anyone with a single command.

<a id="open-tanuki"></a>

It is with these five core principles in mind that I have designed Open TANUKI, the Open Theoretical and Algorithmic Nexus for Understanding, Knowledge, and Information, a completely open-source and permissively-licensed Lean- and AI-powered mathematical database for results in arithmetic and algebraic complexity theory. Here are the ways in which Open TANUKI embodies each of these principles.

**1. Verifiability:** Every result listed on the site and accepted into the database has a full formal proof written in Lean and a readable, well-organized proof graph, allowing humans to easily read the statements and verify that the formal proof really established that which it is intended to prove [\[16\]](#ref-16).

**2. Accessibility:** Open TANUKI and all of the data and code it contains is 100% open-source and free for all to use for any purpose; it’s made available under the permissive [MIT](https://opensource.org/license/mit) and [CC BY](https://creativecommons.org/licenses/by/4.0/) licenses and all repositories are freely accessible, with no institutional affiliation or permission required, unlike the enormous amount of subscription-based scientific journals.

**3. Navigability:** All of the information is in one central database, and results are organized into pages based on the objects with which they are associated. The research frontier is updated as new results come in and Lean proofs are supplied for them. Proofs and circuits are easy to find and navigate with attractive graphs and visuals that make understanding an artifact simple.

**4. Extensibility:** Researchers can see exactly what the status of a given problem is and understand the frontier before they conduct their own work. Open TANUKI encourages pull requests submitting new results to the site, and contributors will be credited for what they contribute. The entire mathematical community—and the world, for that matter—can attack the frontier of what is known together, and Open TANUKI can be used to systematically narrow the range of open problems with the goal of closing them all, one at a time.

**5. Applicability:** All algorithms and circuits recorded on the site that are computationally feasible are implemented in efficient C kernels supporting all major architectures, and they can easily be installed on any machine using the [`opentanuki`](https://github.com/opentanuki/opentanuki) Python package with a single command. This makes applying a new discovery not a project consuming hundreds of hours, but something automatic and completely open.

In order to demonstrate the advantage that applying these five principles to mathematical research with AI and formal verification possess, Open TANUKI presents formalizations of thousands of results from the literature, along with thousands of computational implementations of classical circuits and algorithms. A complete formalization of the algebraic and arithmetic complexity theory literature has not yet been completed, but it is progressing every day and making its way to the database at a rapid rate.

<a id="problems"></a>

Open TANUKI also presents hundreds of completely new results, including hundreds of new circuits never seen before in the literature and some complete and partial solutions to major open problems. I present these four particular items as partial solutions to open problems in algebraic complexity theory and invite researchers to build on what Open TANUKI has achieved in order to create an ongoing dialogue and start building the future of the field:

**1. The tensor rank of octonion multiplication.** Let $T_{\mathrm{split},F}$ be the multiplication tensor of the split octonion algebra over a field $F$, and let $\mathrm{R}_F(T)$ denote the tensor rank of $T$ over $F$, i.e. the least number of rank-one tensors whose sum is $T$. Open TANUKI includes the result that, in characteristic $2$,

$$
\mathrm{R}_F(T_{\mathrm{split},F})=19\,.
$$

It additionally shows that, if $\operatorname{char}(F)\ne 2$, $|F|>5$, and there exists $i\in F$ with $i^2=-1$, then

$$
\mathrm{R}_F(T_{\mathrm{split},F})=20\,.
$$

The rank satisfies $20\leq\mathrm{R}_F(T_{\mathrm{split},F})\leq21$ over the remaining fields of characteristic different from $2$, but the exact rank in this setting is not known [\[17\]](#ref-17) [\[18\]](#ref-18). Furthermore, for the real normed division octonions with multiplication tensor $T_{\mathbb{O}}$,

$$
20\leq\mathrm{R}_{\mathbb{R}}(T_{\mathbb{O}})\leq24\,.
$$

The remaining gap is to differentiate between $20$ and $21$ for the open fields for split octonions and solving the problem for the real numbers.

**2. The non-additivity of tensor rank.** In general, for tensors $T$ and $S$ over a common field $F$ with $T\oplus S$ denoting their block-diagonal direct sum,

$$
\mathrm{R}_F(T\oplus S)<\mathrm{R}_F(T)+\mathrm{R}_F(S)
$$

can hold [\[19\]](#ref-19) [\[20\]](#ref-20). Open TANUKI presents the first explicit constructive counterexamples, which are tensors with integral values with collective rank around $5000$ [\[21\]](#ref-21). Not much is known between this moderately-sized pair and the best bounds known on the lower side: help answer the question of exactly when tensor rank is and is not additive!

**3. The tensor rank and arithmetic complexity of Cayley–Dickson multiplication.** Let $A_n$ be the standard Cayley–Dickson algebra of rank $N:=2^n$ over a nonzero unital commutative ring $R$ with $2\in R^\times$, and let $T_n$ be its multiplication tensor. Open TANUKI includes a proof that the tensor rank satisfies

$$
N\leq\mathrm{R}_R(T_n)=O\!\bigl(N(1+\log^* n)\bigr)\,,
$$

where $\log^*$ represents the base-2 logarithm applied enough times to reach a value at most $1$. It is also shown that the arithmetic complexity of the Cayley–Dickson product, counting additions, subtractions, and multiplications (including scalar multiplications) with arbitrary constants in $R$ and requiring polynomial identities satisfies

$$
\begin{aligned}
\mathrm{AC}_R(T_n)&=\Omega\!\bigl(N\sqrt{\log N}\bigr),\\
\mathrm{AC}_R(T_n)&=O_{\varepsilon}\!\bigl(N(1+\log N)^{1/2+\varepsilon}\bigr)
\quad\text{for every }\varepsilon>0
\end{aligned}
$$

when $R$ is a $\mathbb{Q}$-algebra. Equivalently, $\mathrm{AC}_R(T_n)=N(\log N)^{1/2+o(1)}$ as $n\to\infty$ [\[18\]](#ref-18) [\[22\]](#ref-22). This is the second example of a XOR convolution with this arithmetic complexity, and the first example of a tensor with a rank range like this. Can we bridge the gap and make algebraic complexity theory history together?

**4. The tensor rank of $3\times 3$ matrix multiplication.** Let $M_{\langle 3,3,3\rangle}$ denote the multiplication tensor of two $3\times 3$ matrices. It is known that

$$
\mathrm{R}_{\mathbb{Z}}(M_{\langle 3,3,3\rangle})=23\,,
$$

where $\mathrm{R}_{\mathbb{Z}}$ is the minimum length of a bilinear decomposition with integer coefficients [\[23\]](#ref-23) [\[24\]](#ref-24). Previously, the best bound over $\mathbb{C}$ was

$$
21\leq\mathrm{R}_{\mathbb{C}}(M_{\langle 3,3,3\rangle})\leq23\,,
$$

[\[25\]](#ref-25) [\[23\]](#ref-23) and Open TANUKI contributes a Lean proof [\[21\]](#ref-21) establishing that

$$
22\leq\mathrm{R}_{\mathbb{C}}(M_{\langle 3,3,3\rangle})\leq23\,.
$$

How quickly can we bridge the gap over $\mathbb{C}$ and prove that the rank is exactly $22$ or $23$?

<a id="project2030"></a>

Open TANUKI is limited to algebraic and arithmetic complexity theory because these are my main interests and the fields in which I have the strongest background. The revolution of AI and formal verification in mathematics and the five principles of mathematical infrastructure that can accommodate it are by no means limited to these fields. One goal of Open TANUKI is to be a beacon and a guide to show the mathematical community what mathematics research can, should, and will look like in 10 years, and to be the first to bring about this revolution. I call upon you, the reader, to help bring these ideas to other fields as well.

Open TANUKI is releasing on January 1st, 2027 to mark the idea that 2026 is the end of the metaphorical Stone Age of human mathematics in which we were limited by our ability to do human mathematical labor and that 2027 is the beginning of a new era in which abstract mathematical reasoning itself is made cheap and scalable and is increasingly attacked in the realm of computation in a way which allows everyone to access and contribute to mathematical knowledge freely. I strongly believe that, with the help of the mathematical community, independent researchers, and citizen scientists alike, we as a species can solve **every major problem in classical mathematics** (i.e. every major question that researchers were trying to answer at the end of 2026) **by 2030**.

Let’s do our best together to make this goal a reality and take humanity to the next level with this new technology, starting by updating our infrastructure and mastering the age-old mysteries of mathematics. Happy New Year, and happy new era to human science, technology, and mathematics!

\#project2030

<a id="works-cited"></a>

## Works cited

<a id="ref-1"></a>

**[1]** Kaufman, E. L., Lord, M. W., Reese, T. W., & Volkmann, J. (1949). The discrimination of visual number. *The American Journal of Psychology, 62*(4), 498–525. <https://doi.org/10.2307/1418556>

<a id="ref-2"></a>

**[2]** Whipple Museum of the History of Science. (n.d.). *A brief history of calculating devices*. University of Cambridge. <https://www.whipplemuseum.cam.ac.uk/explore-whipple-collections/calculating-devices/brief-history-calculating-devices>

<a id="ref-3"></a>

**[3]** Turing, A. M. (1937). On computable numbers, with an application to the Entscheidungsproblem. *Proceedings of the London Mathematical Society, s2-42*(1), 230–265. <https://doi.org/10.1112/plms/s2-42.1.230>

<a id="ref-4"></a>

**[4]** Greiffenhagen, C. (2024). Checking correctness in mathematical peer review. *Social Studies of Science, 54*(2), 184–209. <https://doi.org/10.1177/03063127231200274>

<a id="ref-5"></a>

**[5]** Tsoukalas, G., Kovsharov, A., Shirobokov, S., Surina, A., Firsching, M., Bérczi, G., Ruiz, F. J. R., Suggala, A., Wagner, A. Z., Wieser, E., Yu, L., Huang, A., Horváth, M. Z., Ferrauiolo, A., Michalewski, H., Grosu, C., Lockhart, E., Hubert, T., Balog, M., … Chaudhuri, S. (2026). Advancing mathematics research with AI-driven formal proof search. *Science, 394*(6820), 234–239. <https://doi.org/10.1126/science.aej2213>

<a id="ref-6"></a>

**[6]** Lean Prover Community. (2026). *Riemann hypothesis: Lean formalization of the Riemann Hypothesis and GRH for Dirichlet L-functions (Alpöge, 2026-11-20)* [Computer software]. GitHub. <https://github.com/leanprover-community/riemann-hypothesis>

<a id="ref-7"></a>

**[7]** Bloom, T. F., Sawin, W., Schildkraut, C., & Zhelezov, D. (2026). *The sum-product conjecture is false for real numbers* [Preprint]. arXiv. <https://arxiv.org/abs/2605.28781>

<a id="ref-8"></a>

**[8]** OpenAI. (2026, September 24). *Every four-dimensional Kakeya set has full Hausdorff dimension* [Preprint]. GitHub. <https://github.com/openai/math/tree/main/preprints/Every-four-dimensional-Kakeya-set-has-full-Hausdorff-dimension-September-24-2026>

<a id="ref-9"></a>

**[9]** Sutherland, A. V. (2026, December 8). *Verification files for two Lean proofs that the smooth Poincaré conjecture fails in dimension four*. Massachusetts Institute of Technology. <https://math.mit.edu/~drew/exotic4sphere/>

<a id="ref-10"></a>

**[10]** de Moura, L., & Ullrich, S. (2021). The Lean 4 theorem prover and programming language. In A. Platzer & G. Sutcliffe (Eds.), *Automated deduction – CADE 28* (pp. 625–635). Springer. <https://doi.org/10.1007/978-3-030-79876-5_37>

<a id="ref-11"></a>

**[11]** Mathematics and Statistics Panel, Publication Forum. (2026, October 21). *Advanced AI and scientific publications: Early evidence from mathematics* [Statement]. Federation of Finnish Learned Societies. <https://www.tsv.fi/sites/default/files/documents/statement_advanced_ai_and_scientific_publications_1.pdf>

<a id="ref-12"></a>

**[12]** Björk, B.-C., & Solomon, D. (2013). The publishing delay in scholarly peer-reviewed journals. *Journal of Informetrics, 7*(4), 914–923. <https://doi.org/10.1016/j.joi.2013.09.001>

<a id="ref-13"></a>

**[13]** Poonen, B. (n.d.). *Advice*. Massachusetts Institute of Technology. <https://www-math.mit.edu/~poonen/advice.html>

<a id="ref-14"></a>

**[14]** Lamport, L. (2023, December 9). *Some data on the frequency of errors in mathematics papers* [Revised report; original dated September 14, 2022]. <https://lamport.org/pubs/statistics.pdf>

<a id="ref-15"></a>

**[15]** Lamport, L. (1995). How to write a proof. *The American Mathematical Monthly, 102*(7), 600–608. <https://doi.org/10.1080/00029890.1995.12004627>

<a id="ref-16"></a>

**[16]** Lean FRO. (n.d.). *Lean 4* [Computer software]. GitHub. <https://github.com/leanprover/lean4>

<a id="ref-17"></a>

**[17]** Lemley, H. (2026b). *char2-octonion-rank: Tensor rank and border rank of split octonion multiplication in characteristic two* [Computer software]. TANUKI-CD. GitHub. <https://github.com/TANUKI-CD/char2-octonion-rank>

<a id="ref-18"></a>

**[18]** Lemley, H. (2026a). *cd-complexity* [Computer software]. TANUKI-CD. GitHub. <https://github.com/TANUKI-CD/cd-complexity>

<a id="ref-19"></a>

**[19]** Shitov, Y. (2019). Counterexamples to Strassen’s direct sum conjecture. *Acta Mathematica, 222*(2), 363–379. <https://doi.org/10.4310/ACTA.2019.v222.n2.a3>

<a id="ref-20"></a>

**[20]** Borovik, V., Flavi, C., Pielasa, P., Shatsila, A., & Song, J. (2025). *On the construction of a counterexample to Strassen’s rank additivity conjecture* [Preprint]. arXiv. <https://arxiv.org/abs/2507.17890>

<a id="ref-21"></a>

**[21]** Open TANUKI. (2026). *Open TANUKI machine proofs* [Computer software]. GitHub. <https://github.com/opentanuki/lean-proofs>

<a id="ref-22"></a>

**[22]** OpenAI. (2026, November 24). *The logarithmic exponent of finite Fourier transforms* [Preprint]. GitHub. <https://github.com/openai/math/tree/main/preprints/The-logarithmic-exponent-of-finite-Fourier-transforms-November-24-2026>

<a id="ref-23"></a>

**[23]** Laderman, J. D. (1976). A noncommutative algorithm for multiplying 3 × 3 matrices using 23 multiplications. *Bulletin of the American Mathematical Society, 82*(1), 126–128. <https://doi.org/10.1090/S0002-9904-1976-13988-2>

<a id="ref-24"></a>

**[24]** Tomar, T. S. (2026). *The rank of 3 × 3 matrix multiplication over F₂ is 23* [Preprint]. arXiv. <https://arxiv.org/abs/2610.11823>

<a id="ref-25"></a>

**[25]** Ivanov, A. (2026, October 12). *A lower bound of 21 for 3 × 3 matrix multiplication over every field* (Version 0.1.1) [Computer software]. Zenodo. <https://doi.org/10.5281/zenodo.23324839>

