# Module 13 reflection

In Module 12 I tested registration and login by sending requests through Swagger UI. That made it easy to see a status code, but it left me with a question. What would someone see if they entered the wrong password on an actual login page?

I approached that question with two different tests. For a short registration password, the browser should explain the minimum length before it sends anything. The Playwright test watches for outgoing POST requests and checks that none were sent. For an incorrect login password, the browser has to contact the server. That test checks both the 401 response and the error message on the page. It also checks that the failed login left no access token in the new session.

Another challenge was connecting the email form to an API that already supported usernames. I kept the existing routes and reused the authentication logic so both interfaces check the same stored password hash. After login, the page uses the access token to request the user's saved calculations. Seeing the count after a reload helped me understand the difference between receiving a token and using it to access protected data.

The coverage report measures the Python code. I still needed browser tests to catch issues such as a missing click handler or an error message that never appeared. Keeping Chromium in the test image also lets the runtime image serve the pages without carrying the browser installation.
