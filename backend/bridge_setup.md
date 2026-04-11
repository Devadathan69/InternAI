# 🌉 Google Bridge Setup Guide

To bypass hosting blocks and send 500 emails/day for free, follow these simple steps to create your own "Bridge."

## Step 1: Create the Script
1. Go to **[script.google.com](https://script.google.com)**.
2. Click **+ New Project**.
3. Delete any code you see and paste the following:

```javascript
function doPost(e) {
  var data = JSON.parse(e.postData.contents);
  var options = {};
  
  if (data.attachment) {
    var blob = Utilities.newBlob(Utilities.base64Decode(data.attachment), 'application/pdf', data.filename);
    options.attachments = [blob];
  }
  
  try {
    GmailApp.sendEmail(data.to, data.subject, data.body, options);
    return ContentService.createTextOutput(JSON.stringify({status: "success"}))
      .setMimeType(ContentService.MimeType.JSON);
  } catch (err) {
    return ContentService.createTextOutput(JSON.stringify({status: "error", message: err.toString()}))
      .setMimeType(ContentService.MimeType.JSON);
  }
}
```

---

## Step 2: Deploy as Web App
1. Click the blue **Deploy** button at the top right.
2. Select **New Deployment**.
3. For "Select type", click the gear icon and choose **Web App**.
4. **Description**: `InternAI Bridge`
5. **Execute as**: `Me` (your email)
6. **Who has access**: `Anyone` (don't worry, only your backend knows your specific URL).
7. Click **Deploy**.

---

## Step 3: Authorize & Copy URL
1. Click **Authorize Access** and sign in to your Google Account.
2. Click **Advanced** -> **Go to Project (unsafe)** (Google shows this because it's a private script).
3. Click **Allow**.
4. You will see a **Web App URL**. **Copy it!**

---

## Step 4: Use in Dashboard
Paste that URL into the **Google Bridge URL** field in your InternAI Settings.

✅ **Done!** You can now send internship applications directly from your Gmail.
