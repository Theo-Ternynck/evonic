# Source Extract

## PPTX: 20260506_AI Orchestrator Challenge (1).pptx
- Slides: 11
- Extracted text words: 1361
- Media files: 5
- Embedded objects: 4

### Slides
#### Slide 1
- AI Orchestrated Business Development with Partners for Specialty Nutrition Feed Additives
- May 2026 | Evonik Specialty Nutrition
- Value for Business: Time-to-market is an important value driver in innovation. This topic is very strategic in its outlook and has the potential to save many time consuming „iteration loops“ we face today when discussions about potential new trade products and the right business set-up take place.

#### Slide 2
- Video
- May 2026 | AI Orchestrator Animal Nutrition

#### Slide 3
- Job-to-be-done
- As is situation: Specialty Nutrition Feed additives markets are characterized by some global players and many smaller companies, often rather regionally active only As a global player Evonik needs to permanently innovate and launch new products in different sub-markets which can‘t come from its own R&D pipeline only. We therefore need to work with partners Identifying suitable partners is a tedious task and finding the right one for a specific constellation is more often luck than anything else. While it is easy to scout large established players, smaller players often have a limited web presence, do not participate in all global trade shows, or simply see no requirement to expand beyond their current business size and therefore stay mostly hidden. We need to monitor activity in online communities, read papers and magazines, observe authority and market communication etc. etc. etc. We do not have enough time to do this systematically We aim to identify hidden champions and help them scale their products via a partnership agreement
- May 2026 | AI Orchestrator Animal Nutrition
- Job-to-be-done: The idea is to develop a genAI ‑driven tool capable of crawling relevant websites (list will be provided and should be extended by the tool itself), monitor discussions in online communities, observe communications from authorities, screen competitor behavior , etc. The tool should be capable in creating a visualization of the global network of players in animal nutrition, including the hidden champions It should be able to identify relation ships between these entities , and be able to answer questions and queries towards portfolio „ I as a partnership and marketing manager in Specialty Nutrition seek a tool that allows me to monitor the global feed additives and nutrition market. I want to know who is out there, what products they are producing and/or selling, when have these products been launched, who are they working with, and how does their distribution network look. I want to be able to find suitable partners based on a specific scenario I have drafted and draft a first business case for a scenario” (see slides to follow).

#### Slide 4
- WITH WHOM WHERE & HOW?
- In my role as partnership and strategic marketing manager I typically think in this sequence
- May 2026 | AI Orchestrator Animal Nutrition
- WHAT FOR? Customer Challenge and target markets
- HOW TO? Product Idea
- Toll manufacturing
- Trading Good
- Own production
- Pre-/Pro-/Postbiotic
- Organic Acid
- Amino Acid
- Phytogenic
- Emulsifiers
- New to the world
- Combination product
- Combination of the above
- Examples: „How can I reduce or phase out the use of antibiotics while maintaining health & performance for species X in growing phase Y (e.g. broilers in the starter phase)“ „I need to lower feed-costs and improve feed-conversion to stay competitive in current market conditions“ „I want to reduce diseases and mortality under heat stress for laying hens in India“
- Joint Development
- User Story

#### Slide 5
- Step 1: I need to find the right partners to work with
- May 2026 | AI Orchestrator Animal Nutrition
- Company Profile […] Portfolio […] Partnership […] Distributors […] Recent News / Noteworthy News […]
- Golden Sun Nutrition Ltd
- “Find all tier 1 suppliers of enzymes for animal nutrition. Who are they working with today and where are they selling their products”
- Job to be done: Crawl publicly available sources and build a database of specialty feed additive players world-wide
- Sources: Forums / News / Company Websites / Investors / Trade registers / Certifiers
- User Story

#### Slide 6
- Step 2: For the companies identified I am building a business case. In which countries can I sell their products and what are the landed cost*
- May 2026 | AI Orchestrator Animal Nutrition
- Optimization Targets Tax & tariffs Trade restrictions Production setup & cost
- Product Specification
- Supplier / Partner / Setup Selection
- Key Countries for Distribution
- Landed Cost Analysis
- Constant iteration
- “Ask me what information you need and guide me in building a proper business case. Prepare different scenarios for me that I can take into further evaluation”
- *) landed cost for comparing alternatives do not need exact production costs but relative differences based on industry indicesI I t includes estimated transport costs and tariffs .
- Once most promising scenarios have been identified the experts from regulatory, quality and supply chain are involved for detailed evaluations (Step 3)

#### Slide 7
- Step 3: I need to forward the selected cases to our regulatory and quality teams. They need data!
- I need detailed information on the products, like safety data sheets, technical data sheets, product information brochures (if available) If possible, I need pictures of product labels (so allow for checks of regulatory details) I need to know about the regulatory status in the global/local registration databases Europe: https://ec.europa.eu/food/food-feed-portal/screen/feed-additives/search US: https://www.hfpappexternal.fda.gov/scripts/fdcc/index.cfm?set=FoodSubstances ; https://www.hfpappexternal.fda.gov/scripts/fdcc/index.cfm?set=SCOGS In China the agency is called MARA. Here a document with some insight: https://apps.fas.usda.gov/newgainapi/api/Report/DownloadReportByFileName?fileName=Feed%20Additives%20and%20Ingredients%20Catalogs%20Updates_Beijing_China%20-%20People%27s%20Republic%20of_CH2025-0001.pdf Etc. I need the HS code for tariffs Etc. Create a holistic information package that I can use to brief the experts without having to talk to the potential partner first!
- May 2026 | AI Orchestrator Animal Nutrition

#### Slide 8
- Expectations & Resources
- Step1 Develop a concept for gathering the publicly available information and storing it in a way that the relationships between the entities can be found, analyzed, stored and finally visualized in a graphical representation Build a chatbot on top to allow queries and questioning the relations between the entities Develop concept how this database can grow and scale over time Resources Collection of newsletters and information sources for relevant press releases Extract from Certification body database (list of certified production assets) Experts for interview Step2 Build UI on top for filtering, asking right questions to classify request and show answer- driven by genAI Implement simple business case builder based that requests relevant information Step3 Build smart search and information extractor tool to create expert briefing packages; draw on information in web and Step1
- May 2026 | AI Orchestrator Animal Nutrition

#### Slide 9
- Challenges for a demo
- May 2026 | AI Orchestrator Animal Nutrition
- Challenge 1: “We need a new supplier for an already existing product in our Portfolio, SpeoCare T60.” https://products.evonik.com/assets/43/39/9818_02_RZ_Flyer_SpeoCare_PIG_CHICKEN_6s_EN_260114_1_preview_Bogen_EN_Asset_3954339.pdf
- Specification: Minimum 60% tributyrin content
- Challenge 2: “We need a new supplier for a mix of phytogenic compounds targeting Eimeria”
- Countries and volumes for d istribution (identical for each challenge): US (1000 tons per year) EU (500 tons per year) India (500 tons per year) South Africa (100 tons per year)
- Specification: Rich in saponins No pesticide contamination
- Bonus Challenge: “We have an idea for a combination product to address post weaning diarrhea in piglets . We need a formic acid, and a chili powder supplier. Those two compounds should be tolled to a finished product. ”
- Specification: 3% Chili Powder (minimum 0.5% capsaicin concentration) Minimum 50% formic acid
- Use your demonstrator to develop 3 scenarios for each challenge

#### Slide 10
- Comments
- The topic is rather „ big “ in scope for the short time of the challenge However , it also provides a „nice playground “ for creativity and productive use of various skillsets the participants have Step1: Designing the data base , information inflow , classification and storage ; graphical representation is a more technical task challenging those with „IT skills “. Here more the scaleable concept and creativity regarding back- and frontend is important . Step2: In this part the less technical can work on the buiness case design agent , building on information from Step1 and stucturing the in- and outputs for creating scenarios . Focus is less on absolute correct values but enabling relative comparisions based on landed cost . Step3: be creative Evonik experts will be „at hand “ to guide and avoid that the group „ gets lost on the way “. Scoping and narrowing the task down to a doable scale will be supported .
- May 2026 | AI Orchestrator Animal Nutrition

#### Slide 11
- No extractable text.

## XLSX: Data Sources.xlsx
- Shared strings: 16436

### Tables
- Table1 (A1:D79): Websites to crawl, Sector, Region , Language
- Table13 (A1:H33619): Primary-Key, Secondary-Key, Ingredients, Site-Name, Type, Country, City, FAMIQS-Website

### Sheets
#### News sites (80 rows x 41 columns, 277 non-empty cells)
- Websites to crawl | Sector | Region | Language
- https://www.thepigsite.com/ | Swine | Global | English
- https://www.thepoultrysite.com/latest?section=news | Poultry | Global | English
- https://www.feedstrategy.com |  | Global | English
- https://www.cna-ecuador.com/noticias/ | Poultry | South America | Spanish
- https://www.revistaleiteintegral.com.br/ | Ruminant | South America | Portuguese
- https://www.milkpoint.com.br/ | Ruminant | South America | Portuguese
- https://modernpoultry.media/?mp=1705071356710 | Poultry | Global | English
- CSV extract: outputs/architecture-source-extract/News_sites.csv

#### FAMIQS-Export (33619 rows x 8 columns, 235341 non-empty cells)
- Primary-Key | Secondary-Key | Ingredients | Site-Name | Type | Country | City | FAMIQS-Website
- FAM-1993 | 3931804 | Choline Chloride (Chemical) | ECO NUTRITION (HONGKONG) LIMITED |  | CHINA | hongkong | https://famiqs.viasyst.net/certificate/3931804/0
- FAM-1993 | 3931804 | DL-Methionine (Chemical) | ECO NUTRITION (HONGKONG) LIMITED |  | CHINA | hongkong | https://famiqs.viasyst.net/certificate/3931804/0
- FAM-1993 | 3931804 | Dicalcium Phosphate (Chemical) | ECO NUTRITION (HONGKONG) LIMITED |  | CHINA | hongkong | https://famiqs.viasyst.net/certificate/3931804/0
- FAM-1993 | 3931804 | Isoleucine produced by Corynebacterium glutamicum CGMCC 7.405 (Bioprocess) | ECO NUTRITION (HONGKONG) LIMITED |  | CHINA | hongkong | https://famiqs.viasyst.net/certificate/3931804/0
- FAM-1993 | 3931804 | Isoleucine produced by Corynebacterium glutamicum CICC 23798 (Bioprocess) | ECO NUTRITION (HONGKONG) LIMITED |  | CHINA | hongkong | https://famiqs.viasyst.net/certificate/3931804/0
- FAM-1993 | 3931804 | Isoleucine produced by Corynebacterium glutamicum HD03 CCTCC M2023318 (Bioprocess) | ECO NUTRITION (HONGKONG) LIMITED |  | CHINA | hongkong | https://famiqs.viasyst.net/certificate/3931804/0
- FAM-1993 | 3931804 | L-Arginine produced by Corynebacterium glutamicum CGMCC 20516 (Bioprocess) | ECO NUTRITION (HONGKONG) LIMITED |  | CHINA | hongkong | https://famiqs.viasyst.net/certificate/3931804/0
- CSV extract: outputs/architecture-source-extract/FAMIQS-Export.csv
