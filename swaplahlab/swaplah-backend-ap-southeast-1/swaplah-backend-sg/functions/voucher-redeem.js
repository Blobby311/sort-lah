const { DynamoDBClient, UpdateItemCommand, GetItemCommand } = require("@aws-sdk/client-dynamodb");
const ddb = new DynamoDBClient({});
const TABLE_VOUCHERS = process.env.TABLE_VOUCHERS;

exports.handler = async (event) => {
  try {
    const body = JSON.parse(event.body || "{}");
    const { code, storeId = "default" } = body;
    if (!code) return reply(400, { error: "code required" });

    // ensure active
    const g = await ddb.send(new GetItemCommand({ TableName: TABLE_VOUCHERS, Key: { pk: { S: code } } }));
    if (!g.Item) return reply(404, { error: "voucher not found" });
    const status = g.Item.status?.S || "active";
    if (status !== "active") return reply(409, { error: `voucher status is ${status}` });

    const r = await ddb.send(new UpdateItemCommand({
      TableName: TABLE_VOUCHERS,
      Key: { pk: { S: code } },
      UpdateExpression: "SET #s = :redeemed, redeemedAt = :t, storeId = :store",
      ConditionExpression: "#s = :active",
      ExpressionAttributeNames: { "#s": "status" },
      ExpressionAttributeValues: {
        ":active":   { S: "active" },
        ":redeemed": { S: "redeemed" },
        ":t":        { S: new Date().toISOString() },
        ":store":    { S: storeId }
      },
      ReturnValues: "ALL_NEW"
    }));

    return reply(200, { ok: true, voucher: { code, status: r.Attributes.status.S } });
  } catch (e) {
    console.error(e);
    return reply(500, { error: "redeem failed", details: String(e) });
  }
};

function reply(status, body) {
  return { statusCode: status, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
}
