import { useEffect, useRef, useState } from "react";
import {
  Box,
  Button,
  Text,
  VStack,
  AspectRatio,
  HStack,
  Image,
  Spinner,
  Badge,
} from "@chakra-ui/react";
import { openCamera, snapshot, stopCamera } from "../lib/camera";
import { detectUnderArmourLocal } from "../lib/api";

type Props = {
  title: string;
  microcopy?: string;
  value?: Blob | null;            // current captured image (if any)
  onShot: (blob: Blob) => void;   // when user snaps
  onRetake?: () => void;          // when user retakes
  sharedStream?: MediaStream | null; // shared camera stream
  onStreamReady?: (stream: MediaStream) => void; // callback when stream is ready
};

export default function CameraStep({
  title,
  microcopy,
  value,
  onShot,
  onRetake,
  sharedStream,
  onStreamReady,
}: Props) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [loading, setLoading] = useState(false);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [localStream, setLocalStream] = useState<MediaStream | null>(null);
  
  // Real-time detection state
  const [detecting, setDetecting] = useState(false);
  const [detectedBrand, setDetectedBrand] = useState<string | null>(null);
  const [detectionConfidence, setDetectionConfidence] = useState<number | null>(null);
  const [showDetectionBox, setShowDetectionBox] = useState(false);

  const hasShot = !!value || !!previewUrl;

  // Build preview URL from incoming value if provided
  useEffect(() => {
    if (value) {
      const url = URL.createObjectURL(value);
      setPreviewUrl(url);
      return () => URL.revokeObjectURL(url);
    } else {
      setPreviewUrl(null);
    }
  }, [value]);

  // Use shared stream if available, otherwise create local stream
  useEffect(() => {
    let mounted = true;
    
    (async () => {
      if (hasShot) return;
      
      // If we have a shared stream, use it
      if (sharedStream && videoRef.current) {
        videoRef.current.srcObject = sharedStream;
        await videoRef.current.play();
        return;
      }
      
      // Otherwise, create a new stream only if we don't have one
      if (!localStream && videoRef.current) {
        try {
          setLoading(true);
          const s = await openCamera(videoRef.current);
          if (mounted) {
            setLocalStream(s);
            onStreamReady?.(s);
          }
        } catch (e) {
          console.error("Camera error:", e);
          alert("We couldn't access the camera. Please allow permissions or try another device.");
        } finally {
          setLoading(false);
        }
      }
    })();

    return () => {
      // Don't stop shared stream, only local stream
      if (localStream && !sharedStream) {
        stopCamera(localStream);
      }
    };
  }, [hasShot, sharedStream, localStream, onStreamReady]);

  // Real-time detection when camera is active
  useEffect(() => {
    if (hasShot || !videoRef.current) return;
    
    const interval = setInterval(async () => {
      if (videoRef.current && !detecting) {
        try {
          setDetecting(true);
          const canvas = document.createElement('canvas');
          const ctx = canvas.getContext('2d');
          if (ctx) {
            canvas.width = videoRef.current.videoWidth;
            canvas.height = videoRef.current.videoHeight;
            ctx.drawImage(videoRef.current, 0, 0);
            
            canvas.toBlob(async (blob) => {
              if (blob) {
                try {
                  const result = await detectUnderArmourLocal(blob);
                  if (result && result.brand) {
                    setDetectedBrand(result.brand);
                    setDetectionConfidence(result.confidence);
                    setShowDetectionBox(true);
                  } else {
                    setShowDetectionBox(false);
                  }
                } catch (e) {
                  console.log("Detection error:", e);
                }
              }
              setDetecting(false);
            }, 'image/jpeg', 0.8);
          }
        } catch (e) {
          console.log("Detection error:", e);
          setDetecting(false);
        }
      }
    }, 2000); // Check every 2 seconds
    
    return () => clearInterval(interval);
  }, [hasShot, detecting]);

  async function take() {
    if (!videoRef.current) return;
    const blob = await snapshot(videoRef.current);
    onShot(blob);
    const url = URL.createObjectURL(blob);
    setPreviewUrl(url);
    // Don't stop the stream - keep it alive for next step
  }

  function retake() {
    // clear preview but keep camera running
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl(null);
    onRetake?.();
    // Camera stays active for retake
  }

  return (
     <VStack align="stretch" gap={3}>
      {/* Title */}
      <Text fontSize="md" fontWeight="semibold">
        {title}
      </Text>

      {/* Camera / Preview — aim for ~60% viewport height */}
      <Box w="100%" minH="60vh" display="flex" alignItems="center" justifyContent="center">
        {previewUrl ? (
          <Box w="100%" maxW="720px">
            <Image
              src={previewUrl}
              alt="Captured"
              w="100%"
              h="auto"
              rounded="xl"
              borderWidth="1px"
            />
          </Box>
        ) : (
          <Box w="100%" maxW="720px" position="relative">
            <AspectRatio ratio={16 / 9} bg="black" rounded="xl" overflow="hidden" borderWidth="1px">
              <video ref={videoRef} playsInline muted />
            </AspectRatio>
            
            {/* Real-time detection overlay */}
            {showDetectionBox && detectedBrand && (
              <Box
                position="absolute"
                top="10px"
                right="10px"
                bg="rgba(0,0,0,0.8)"
                color="white"
                p={2}
                rounded="md"
                fontSize="sm"
                zIndex={10}
              >
                <HStack>
                  <Badge colorScheme="green">LIVE</Badge>
                  <Text fontWeight="bold">{detectedBrand}</Text>
                  {detectionConfidence && (
                    <Text fontSize="xs">({Math.round(detectionConfidence * 100)}%)</Text>
                  )}
                </HStack>
              </Box>
            )}
            
            {/* Detection loading indicator */}
            {detecting && (
              <Box
                position="absolute"
                top="10px"
                left="10px"
                bg="rgba(0,0,0,0.8)"
                color="white"
                p={2}
                rounded="md"
                fontSize="sm"
                zIndex={10}
              >
                <HStack>
                  <Spinner size="xs" />
                  <Text>Detecting brand...</Text>
                </HStack>
              </Box>
            )}
          </Box>
        )}
      </Box>

      {/* Instructions under the camera */}
      {microcopy && (
        <Text fontSize="sm" color="gray.600">
          {microcopy}
        </Text>
      )}

      {/* Actions */}
      <HStack>
        {!previewUrl ? (
           <Button colorScheme="maroon" onClick={take} loading={loading}>
            {loading ? "Opening camera..." : "Snap"}
          </Button>
        ) : (
          <Button variant="outline" onClick={retake}>
            Retake
          </Button>
        )}
      </HStack>
    </VStack>
  );
}
