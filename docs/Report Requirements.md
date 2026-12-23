# Report Requirements

The report is a PDF, written in English or Chinese. It must contain the following parts in order.

1. **Contribution statement (first page of the report, required)**

​	Each member states the parts they were responsible for, the specific work they did, and their contribution percentage. Percentages must sum to 100%, and all members sign or confirm on submission. Example:

| Member (name / student ID) | Responsible for                       | Specific work                                                | Contribution |
| -------------------------- | ------------------------------------- | ------------------------------------------------------------ | ------------ |
| Member A                   | Front end and code generation         | Parser; code generation for expressions and function calls; wrote Chapter 3 | 34%          |
| Member B                   | Validation                            | gcc differential testing framework; random program generator; wrote Chapter 4 | 33%          |
| Member C                   | Optimization and performance analysis | Three pipeline optimizations and experiments; wrote Chapter 5; made the slides | 33%          |

Mark the main author of each chapter. Contribution percentages are considered together with the repository commit history and Q&A performance when determining individual grades.

2. **Roadmap (required)**

   Use a timeline figure or a table to show how the project actually progressed from start to finish:

   - planned milestones and actual completion dates;
   - key decision points: the options you had, which you chose, and why;
   - detours: approaches you abandoned and what you learned from them;
   - who led each phase.

3. **Key prompts (required, 5–10)**

   Pick the prompts that most shaped the project, including ones that failed or whose output you rejected. Record each in this format:

   | Field                   | Content                                                      |
   | :---------------------- | :----------------------------------------------------------- |
   | Goal                    | The problem you were trying to solve                         |
   | Prompt (verbatim)       | Pasted as-is; long code may be cut, but say so               |
   | Gist of the AI's answer | One or two sentences                                         |
   | How you verified it     | The tests, reference tools or hand calculation used to check it |
   | Outcome                 | Adopted, adopted with changes, or rejected; what you changed |
   | Lesson                  | What this prompt taught you about the system or about the AI |

4. **Suggested structure of the main body**

   1. Abstract: problem, method, main conclusions and key numbers
    2. Background: the course concepts involved
    3. Design and implementation
    4. Correctness validation: reference tools, testing method, bugs found and fixed
    5. Experiments: each round written as prediction → result → explanation
    6. Discussion: sensitivity analysis, limitations, phenomena beyond the course models
    7. Conclusion
    8. Appendix: reproduction commands, full data
   
   Writing requirements: every conclusion is backed by data or derivation; every parameter cites its source; every figure and table has a title, axis labels and units.
