Offline region files for **Topo Globe** (Victoria and New South Wales, Australia). Each file covers one 1° × 1° cell (about 88 × 111 km), named by its south-west corner like the Copernicus DEM tiles, e.g. `vic_S38E145.topo` covers 38–37° S, 145–146° E (Melbourne East & Yarra Ranges). New South Wales's files start with `nsw_`, e.g. `nsw_S34E151.topo` (Sydney, Hawkesbury & Central Coast). Victoria is complete, with 40 files; New South Wales is being added.

Install: download the `.topo` file on your phone, open Topo Globe, tap the three dots → **Add region**, and pick the file. Neighbouring regions can be loaded together; contours and routes join across their edges.

Contents per region:
- Elevation: Copernicus DEM GLO-30 at full 1″ (~30 m) resolution, slope-adaptive near-lossless coding (max error 0.25 m on ground flatter than 1:6, 1 m on the steepest ground; contour lines move ≤ 3 m). Lord Howe Island (`nsw_S32E159.topo`) is the exception, because Copernicus is wrong there: its heights come from the 10 m contours and spot heights of the NSW Elevation and Depth theme.
- Waterways and water bodies: Vicmap Hydro (DataVic) in Victoria's files (`vic_`), NSW Hydrography (Spatial Services) in New South Wales's (`nsw_`).
- Roads, tracks, paths and walker points of interest: OpenStreetMap.

Credits and licences:
- Roads, tracks, paths and POIs © OpenStreetMap contributors, Open Database Licence (ODbL) 1.0 – openstreetmap.org/copyright. These region files are a derived database and are also available under the ODbL.
- Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.
- Vicmap Hydro © State of Victoria (Department of Transport and Planning), CC BY 4.0. Changes: clipped to 1° regions, simplified (≤ 4 m) and re-encoded.
- NSW Hydrography, and for the heights of Lord Howe Island the NSW Elevation and Depth theme, © State of New South Wales (Spatial Services, a business unit of the Department of Customer Service NSW). For current information go to spatial.nsw.gov.au. CC BY 4.0. Changes: clipped to 1° regions, simplified (≤ 4 m) and re-encoded.
