const { randomUUID } = require("crypto");

exports.handler = async () => {
  return {
    statusCode: 200,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ sessionId: randomUUID() })
  };
};

