
# Database Enhancement

## Animal Shelter Dashboard

### Artifact

For my third enhancement, I chose the Grazioso Salvara Animal Rescue application that was originally developed in CS-340. The application was written in Python and used MongoDB to store and retrieve animal shelter records. It included an interactive dashboard that allowed users to filter animals based on specific rescue training requirements, view breed distributions, and display geographic information. This was one of my first experiences integrating a database with an interactive user interface.

### Justification

When the original application was developed, my understanding of databases was limited to establishing connections and performing CRUD operations. Much of the data processing occurred within Python after records were retrieved from MongoDB. I chose this project because to explore some of the capabilities of MongoDB that I wasn’t aware of and hadn’t taken advantage of during CS-340.

A major focus of this enhancement was shifting more of the analytical workload to the database itself. I implemented aggregation pipelines to calculate breed frequencies, group animals by age, and determine how many animals qualified for each rescue classification. These pipelines allowed MongoDB to process and summarize the information before returning it to the application.

I crated a compound index based on the fields frequently used to determine rescue eligibility and implemented a performance comparison within the dashboard. When testing against the original dataset of 10,000 records, the indexed water rescue query examined only 17 documents, compared to the 10,000 examined during a collection scan. Improvements were observed across the other rescue classifications, with reductions exceeding 99% in all three cases.

Security was another area that needed attention. The original application contained hardcoded database credentials, which I addressed by moving connection settings to environment variables. I also improved error handling and introduced safeguards to prevent accidental updates or deletions across the entire collection.

The dashboard itself underwent a substantial redesign. I introduced search functionality, additional visualizations, improved animal selection, and a more organized presentation of information. To verify the database enhancements, I developed 37 automated tests using Pytest, all of which passed successfully.

### Course Outcomes

The enhancement addresses outcomes three, four, and five, as identified in my original enhancement plan. The database performance comparisons address outcome three by allowing me to evaluate the efficiency of indexed queries against collection scans. The aggregation pipelines and integration of additional database functionality demonstrates outcome four. I addressed outcome five by separating sensitive configuration information form the source code, improving input validation, and implementing safeguards against unintended database modifications. The original outcome coverage plan remains appropriate.

### Reflection

It was interesting to see how much a difference indexing could make without changing the information being requested. Measuring the number of documents examined gave me a better understanding/appreciation for the importance of database design, and the tradeoffs associated with indexing.

Working with aggregation pipelines was probably the most challenging part. Understanding how the different stages work together took some experimentation, but it was a good indicator about how to think about distributing work between an application and its database.

I also gained more experience with automated testing, particularly when testing operations that modify or delete records. Using temporary collection allowed me to verify these operations without compromising the original dataset.
