@echo off
echo 🚀 Deploying CORS Fix to AWS
echo ================================

cd swaplah-backend-ap-southeast-1\swaplah-backend-sg

echo 📦 Installing dependencies...
npm install

echo 🚀 Deploying to AWS...
npx serverless deploy

echo ✅ CORS fix deployed!
echo 🌐 Your API should now accept requests from localhost:5175 and 5176
echo 📝 Check the output above for the new API URL
