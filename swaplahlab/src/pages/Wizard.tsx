import { useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  Box,
  Button,
  Heading,
  HStack,
  VStack,
  Text,
  SimpleGrid,
  Badge,
  Image,
  Spinner, // NEW
} from "@chakra-ui/react";
import CameraStep from "../components/CameraStep";
import ProgressDots from "../components/ProgressDots";
import { analyze, createSession, getUploadUrls, uploadBlobPresigned, inferBrandFromLogo } from "../lib/api"; // NEW

type SelfReport = { stain: boolean; hole: boolean; fading: boolean; };

export default function Wizard() {
  const { category = "clothing" } = useParams();
  const navigate = useNavigate();

  // session
  const [sessionId, setSessionId] = useState<string>("");

  // steps: 1,2,3 are capture; 4 is review/checkboxes/submit
  const [step, setStep] = useState<1 | 2 | 3 | 4>(1);

  // each shot blob + preview is handled inside CameraStep; we store blobs here
  const [shot1, setShot1] = useState<Blob | null>(null);
  const [shot2, setShot2] = useState<Blob | null>(null);
  const [shot3, setShot3] = useState<Blob | null>(null);

  // NEW — brand auto-detect state (after Step 2 snap)
  const [brandLoading, setBrandLoading] = useState(false);
  const [brandGuess, setBrandGuess] = useState<string | null>(null);
  const [brandConfidence, setBrandConfidence] = useState<number | null>(null);

  // NEW — shared camera stream to avoid repeated permission requests
  const [sharedStream, setSharedStream] = useState<MediaStream | null>(null);

  // final self-report (only shown at step 4)
  const [selfReport, setSelfReport] = useState<SelfReport>({
    stain: false,
    hole: false,
    fading: false,
  });

  const [submitting, setSubmitting] = useState(false);

  // Step labels + microcopy
  const titles = useMemo(() => {
    switch (category) {
      case "pants":
        return [
          { title: "Step 1 of 3 — Front view", hint: "Hold pants straight, waist at top. Fill most of the frame." },
          { title: "Step 2 of 3 — Back/logo", hint: "Show back or any brand patch/logo clearly in the center." },
          { title: "Step 3 of 3 — Material/care label", hint: "Move closer so the label text is readable." },
        ] as const;
      case "shoes":
        return [
          { title: "Step 1 of 3 — Pair from above", hint: "Place both shoes flat, evenly lit, no glare." },
          { title: "Step 2 of 3 — Outsole/tread", hint: "Flip one shoe; show wear level on the sole." },
          { title: "Step 3 of 3 — Inside label", hint: "Show size/brand label up close and sharp." },
        ] as const;
      case "accessories":
        return [
          { title: "Step 1 of 3 — Full item", hint: "Center the item on a plain background." },
          { title: "Step 2 of 3 — Brand mark/engraving", hint: "Fill the frame with the logo or hallmark." },
          { title: "Step 3 of 3 — Material/texture close-up", hint: "Show texture or material label clearly." },
        ] as const;
      default:
        return [
          { title: "Step 1 of 3 — Full front view", hint: "Hold the clothing straight; avoid backlight; fill the frame." },
          { title: "Step 2 of 3 — Logo/collar tag", hint: "Move closer so logo/tag is centered and sharp." },
          { title: "Step 3 of 3 — Material/care label", hint: "Ensure text is readable; hold steady for 1–2 seconds." },
        ] as const;
    }
  }, [category]);

  useEffect(() => {
    (async () => {
      const ses = await createSession();
      setSessionId(ses.sessionId);
    })();
  }, []);

  // Cleanup camera stream when leaving wizard
  useEffect(() => {
    return () => {
      if (sharedStream) {
        sharedStream.getTracks().forEach(track => track.stop());
      }
    };
  }, [sharedStream]);

  // NEW — when Step 2 photo is taken, upload it and infer brand immediately
  useEffect(() => {
    let cancelled = false;
    (async () => {
      if (!sessionId || !shot2) {
        setBrandGuess(null);
        setBrandConfidence(null);
        return;
      }
      try {
        setBrandLoading(true);
        const res = await inferBrandFromLogo(sessionId, shot2);
        if (cancelled) return;
        setBrandGuess(res?.pickedBrand ?? null);
        const top = res?.candidates?.[0];
        setBrandConfidence(typeof top?.confidence === "number" ? top.confidence : null);
      } catch (e) {
        if (!cancelled) {
          setBrandGuess(null);
          setBrandConfidence(null);
        }
      } finally {
        if (!cancelled) setBrandLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, [sessionId, shot2]);

  function canNext(current: 1 | 2 | 3) {
    if (current === 1) return !!shot1;
    if (current === 2) return !!shot2;
    if (current === 3) return !!shot3;
    return false;
  }

  async function onSubmit() {
    if (!shot1 || !shot2 || !shot3) {
      alert("Please capture all three photos first.");
      return;
    }
    setSubmitting(true);
    try {
      console.log("🚀 Starting analysis...");
      console.log("📸 Shots:", { shot1: !!shot1, shot2: !!shot2, shot3: !!shot3 });
      
      const names = ["front.jpg", "logo.jpg", "tag.jpg"];
      const pres = await getUploadUrls(sessionId, names);

      await Promise.all(
        pres.urls.map((u: any, i: number) =>
          uploadBlobPresigned(u.url, [shot1, shot2, shot3][i]!, u.fields)
        )
      );

      const objects = pres.urls.map((u: any) => ({ key: u.key }));
      console.log("🔍 Calling analyze with shots data...");
      
      const res = await analyze({
        sessionId,
        category,
        objects,
        selfReport,
        shots: [
          { blob: shot1, label: "front" },
          { blob: shot2, label: "logo" },
          { blob: shot3, label: "tag" }
        ]
      });

      console.log("✅ Analysis complete:", res);
      navigate("/result", { state: { result: res } });
    } catch (e) {
      console.error("❌ Analysis failed:", e);
      const errorMessage = e instanceof Error ? e.message : 'Check console for details.';
      alert(`Failed to analyze: ${errorMessage}`);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <VStack align="stretch" gap={6}>
      <Box>
        <Heading size="md" textTransform="capitalize">{category}</Heading>
        {/* Numbered progress: dots for visual, plus a badge */}
        <HStack justify="space-between" mt={2}>
          <ProgressDots step={Math.min(step, 3)} />
          <Badge colorScheme="maroon">Step {step <= 3 ? step : "Review"}</Badge>
        </HStack>
      </Box>

      {/* Steps 1-3: capture with big camera, instructions under */}
      {step === 1 && (
        <CameraStep
          title={titles[0].title}
          microcopy={titles[0].hint}
          value={shot1}
          onShot={(b) => setShot1(b)}
          onRetake={() => setShot1(null)}
          sharedStream={sharedStream}
          onStreamReady={setSharedStream}
        />
      )}
      {step === 2 && (
        <>
          <CameraStep
            title={titles[1].title}
            microcopy={titles[1].hint}
            value={shot2}
            onShot={(b) => setShot2(b)}
            onRetake={() => {
              setShot2(null);
              // NEW — reset brand UI when retaking
              setBrandGuess(null);
              setBrandConfidence(null);
            }}
            sharedStream={sharedStream}
            onStreamReady={setSharedStream}
          />

          {/* NEW — Brand guess UI (shows right under Step 2 camera) */}
          <Box>
            {brandLoading && (
              <HStack mt={2}>
                <Spinner size="sm" />
                <Text fontSize="sm" color="gray.600">Detecting brand…</Text>
              </HStack>
            )}
            {!brandLoading && brandGuess && (
              <HStack mt={2}>
                <Badge colorScheme="purple">Brand guess</Badge>
                <Text fontWeight="semibold">{brandGuess}</Text>
                {typeof brandConfidence === "number" && (
                  <Text fontSize="sm" color="gray.600">({Math.round(brandConfidence)}%)</Text>
                )}
              </HStack>
            )}
            {!brandLoading && !brandGuess && shot2 && (
              <Text mt={2} fontSize="sm" color="gray.600">
                Couldn't confidently read a brand. You can continue or retake the logo photo.
              </Text>
            )}
          </Box>
        </>
      )}
      {step === 3 && (
        <CameraStep
          title={titles[2].title}
          microcopy={titles[2].hint}
          value={shot3}
          onShot={(b) => setShot3(b)}
          onRetake={() => setShot3(null)}
          sharedStream={sharedStream}
          onStreamReady={setSharedStream}
        />
      )}

      {/* Step 4: final review + checkboxes + submit */}
      {step === 4 && (
        <VStack align="stretch" gap={4}>
          <Heading size="sm">Review & confirm</Heading>

          <SimpleGrid columns={{ base: 1, md: 3 }} gap={3}>
            <Thumb label="Front / Full" blob={shot1} />
            <Thumb label="Logo / Back" blob={shot2} />
            <Thumb label="Material Tag" blob={shot3} />
          </SimpleGrid>

          <Box borderTop="1px" borderColor="gray.200" />

          <Box>
            <Text fontWeight="semibold" mb={2}>Quick check (optional)</Text>
            <VStack align="start" gap={2}>
              <Box>
                <input
                  type="checkbox"
                  checked={selfReport.stain}
                  onChange={(e) =>
                    setSelfReport((s) => ({ ...s, stain: e.target.checked }))
                  }
                />
                <Text as="span" ml={2}>I notice stains</Text>
              </Box>
              <Box>
                <input
                  type="checkbox"
                  checked={selfReport.hole}
                  onChange={(e) =>
                    setSelfReport((s) => ({ ...s, hole: e.target.checked }))
                  }
                />
                <Text as="span" ml={2}>I notice holes/tears</Text>
              </Box>
              <Box>
                <input
                  type="checkbox"
                  checked={selfReport.fading}
                  onChange={(e) =>
                    setSelfReport((s) => ({ ...s, fading: e.target.checked }))
                  }
                />
                <Text as="span" ml={2}>Color looks faded/worn</Text>
              </Box>
            </VStack>
          </Box>

          <HStack>
            <Button variant="outline" onClick={() => setStep(3)}>
              Back
            </Button>
            <Button colorScheme="green" onClick={onSubmit} loading={submitting}>
              Submit for Voucher
            </Button>
          </HStack>
        </VStack>
      )}

      {/* Navigation buttons for steps 1-3 */}
      {step <= 3 && (
        <HStack>
          {step > 1 && (
            <Button variant="outline" onClick={() => setStep((s) => (s - 1) as 1 | 2 | 3 | 4)}>
              Back
            </Button>
          )}
          <Button 
            variant="outline" 
            onClick={() => {
              // Stop camera when canceling
              if (sharedStream) {
                sharedStream.getTracks().forEach(track => track.stop());
              }
              navigate("/");
            }}
          >
            Cancel
          </Button>
          {step < 3 ? (
            <Button
              colorScheme="maroon"
              onClick={() => setStep((s) => (s + 1) as 1 | 2 | 3 | 4)}
              disabled={!canNext(step as 1 | 2 | 3)}
            >
              Next
            </Button>
          ) : (
            <Button
              colorScheme="maroon"
              onClick={() => setStep(4)}
              disabled={!canNext(3)}
            >
              Review
            </Button>
          )}
        </HStack>
      )}
    </VStack>
  );
}

function Thumb({ label, blob }: { label: string; blob: Blob | null }) {
  const [url, setUrl] = useState<string | null>(null);
  useEffect(() => {
    if (!blob) { setUrl(null); return; }
    const u = URL.createObjectURL(blob);
    setUrl(u);
    return () => URL.revokeObjectURL(u);
  }, [blob]);
  return (
    <VStack align="stretch" gap={2} borderWidth="1px" rounded="lg" p={2} bg="white">
      <Text fontSize="sm" color="gray.600" fontWeight="medium">
        {label}
      </Text>
      {url ? (
        <Image src={url} alt={label} rounded="md" borderWidth="1px" />
      ) : (
        <Box h="120px" bg="gray.100" rounded="md" borderWidth="1px" />
      )}
    </VStack>
  );
}

