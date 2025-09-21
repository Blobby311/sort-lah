const { spawn } = require('child_process');
const path = require('path');

/**
 * Under Armour Detection API
 * Calls the Python service to detect Under Armour brands and materials
 */

class UnderArmourAPI {
  constructor() {
    this.pythonPath = 'python3'; // Change to 'python' on Windows if needed
    this.servicePath = path.join(__dirname, 'under_armour_service.py');
  }

  /**
   * Detect Under Armour brand and materials from base64 image
   * @param {string} imageBase64 - Base64 encoded image
   * @returns {Promise<Object>} Detection results
   */
  async detectFromBase64(imageBase64) {
    return new Promise((resolve, reject) => {
      const python = spawn(this.pythonPath, [
        this.servicePath,
        '--base64', imageBase64,
        '--json'
      ]);

      let output = '';
      let error = '';

      python.stdout.on('data', (data) => {
        output += data.toString();
      });

      python.stderr.on('data', (data) => {
        error += data.toString();
      });

      python.on('close', (code) => {
        if (code !== 0) {
          console.error('Python service error:', error);
          reject(new Error(`Python service failed with code ${code}: ${error}`));
          return;
        }

        try {
          const result = JSON.parse(output);
          resolve(result);
        } catch (e) {
          console.error('Failed to parse Python output:', output);
          reject(new Error('Failed to parse Python service output'));
        }
      });

      python.on('error', (err) => {
        console.error('Failed to start Python service:', err);
        reject(new Error(`Failed to start Python service: ${err.message}`));
      });
    });
  }

  /**
   * Detect Under Armour brand and materials from image file
   * @param {string} imagePath - Path to image file
   * @returns {Promise<Object>} Detection results
   */
  async detectFromFile(imagePath) {
    return new Promise((resolve, reject) => {
      const python = spawn(this.pythonPath, [
        this.servicePath,
        '--image', imagePath,
        '--json'
      ]);

      let output = '';
      let error = '';

      python.stdout.on('data', (data) => {
        output += data.toString();
      });

      python.stderr.on('data', (data) => {
        error += data.toString();
      });

      python.on('close', (code) => {
        if (code !== 0) {
          console.error('Python service error:', error);
          reject(new Error(`Python service failed with code ${code}: ${error}`));
          return;
        }

        try {
          const result = JSON.parse(output);
          resolve(result);
        } catch (e) {
          console.error('Failed to parse Python output:', output);
          reject(new Error('Failed to parse Python service output'));
        }
      });

      python.on('error', (err) => {
        console.error('Failed to start Python service:', err);
        reject(new Error(`Failed to start Python service: ${err.message}`));
      });
    });
  }

  /**
   * Convert Blob to base64 for Python service
   * @param {Blob} blob - Image blob
   * @returns {Promise<string>} Base64 encoded image
   */
  async blobToBase64(blob) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => {
        const base64 = reader.result.split(',')[1]; // Remove data:image/jpeg;base64, prefix
        resolve(base64);
      };
      reader.onerror = reject;
      reader.readAsDataURL(blob);
    });
  }
}

module.exports = UnderArmourAPI;
