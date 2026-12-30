# Deploy (Amazon S3 + Amazon Location)

The live map runs on S3 static website hosting.

1. **API key:** Console → Amazon Location Service (region **us-east-1**) → *API keys* → *Create API key*.
   - Allowed actions: **Maps** `GetTile`, **Places** `Geocode`, **Routes** `CalculateIsolines` and `CalculateRoutes`
   - Allowed referrers: your site URL plus `/*`
   - Expiry: a date after you need it
2. Put the key into `site/config.js`: `window.REACH_CONFIG = { region: "us-east-1", apiKey: "v1.public..." };`
3. **S3:** create a bucket and upload the *contents* of `site/` (so `index.html` sits at the top level).
   - Turn off *Block all public access* for the bucket.
   - Add a bucket policy allowing `s3:GetObject` on `arn:aws:s3:::<bucket>/*`.
   - *Properties → Static website hosting → Enable*, with index document `index.html`.
4. Open the bucket website endpoint, click the map, and check that the walking area isn't a perfect circle and the legend says "real walk".

**HTTPS:** S3 website endpoints are HTTP only. Putting CloudFront in front gives HTTPS; this account was waiting on AWS verification for CloudFront during the challenge. `amplify.yml` is also included if you'd rather host on AWS Amplify: set `LOCATION_API_KEY` and `LOCATION_REGION` as environment variables.

Cost at demo scale is a few cents: S3 serves about 2 MB, and each click makes two Amazon Location Routes calls. Set an AWS Budget alert anyway.
