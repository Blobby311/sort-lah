const { S3Client, PutObjectCommand } = require("@aws-sdk/client-s3");
const { getSignedUrl } = require("@aws-sdk/s3-request-presigner");
const s3 = new S3Client({});

const BUCKET = process.env.UPLOADS_BUCKET;

exports.handler = async (event) => {
  try {
    const body = JSON.parse(event.body || "{}");
    const { sessionId, files } = body;
    if (!sessionId || !Array.isArray(files) || files.length === 0) {
      return reply(400, { error: "sessionId and files[] required" });
    }

    const now = Date.now();
    const urls = [];
    for (let i = 0; i < files.length; i++) {
      const name = files[i];
      const key = `${sessionId}/${now}-${i}-${name}`;
      const cmd = new PutObjectCommand({ Bucket: BUCKET, Key: key, ContentType: "image/jpeg" });
      const url = await getSignedUrl(s3, cmd, { expiresIn: 900 }); // 15 min
      urls.push({ key, url });
    }
    return reply(200, { urls });
  } catch (e) {
    console.error(e);
    return reply(500, { error: "upload-url failed", details: String(e) });
  }
};

function reply(status, body) {
  return { statusCode: status, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
}

