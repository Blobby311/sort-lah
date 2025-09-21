import { Box, Heading, Text } from "@chakra-ui/react";
import QRCode from "qrcode";
import { useEffect, useRef } from "react";

export default function VoucherCard({ code, percent, expiresAt }: { code: string; percent: number; expiresAt: string; }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  useEffect(() => { if (canvasRef.current) QRCode.toCanvas(canvasRef.current, code, { margin: 1 }); }, [code]);

  return (
    <Box borderWidth="1px" rounded="xl" p={4} bg="white">
      <Heading size="md">{percent}% OFF</Heading>
      <Text fontSize="sm" color="gray.600">Voucher Code: <b style={{fontFamily:"monospace"}}>{code}</b></Text>
      <Text fontSize="xs" color="gray.500">Expires: {new Date(expiresAt).toLocaleString()}</Text>
      <Box mt={3}><canvas ref={canvasRef} /></Box>
      <Text fontSize="xs" color="gray.500" mt={2}>Show this at the counter to redeem.</Text>
    </Box>
  );
}
