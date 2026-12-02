const express = require("express");
const os = require("os");

const app = express();
const port = process.env.PORT || 8000;

app.get("/", (req, res) => {
  const name = process.env.APP_NAME || "Node Demo";
  res.send(
    `<h1>${name}</h1>` +
      "<p>Application Node.js deployee sur notre PaaS.</p>" +
      `<p>Conteneur : ${os.hostname()}</p>`
  );
});

app.listen(port, "0.0.0.0", () => {
  console.log(`Node demo listening on port ${port}`);
});
