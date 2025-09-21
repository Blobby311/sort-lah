import { useLocation, Link as RouterLink } from "react-router-dom";
import { Box, Button, Heading, Text } from "@chakra-ui/react";
import VoucherCard from "../components/VoucherCard";

export default function Result() {
  const loc = useLocation() as any;
  const data = loc.state?.result;

  if (!data) {
    return (
      <Box>
        <Text>No result available. Start again.</Text>
        <RouterLink to="/">
          <Button colorScheme="blue" mt={3}>Home</Button>
        </RouterLink>
      </Box>
    );
  }

  return (
    <Box>
      <Heading size="md" mb={4}>Your Voucher</Heading>
      <VoucherCard code={data.voucher.code} percent={data.voucher.percent} expiresAt={data.voucher.expiresAt} />
      <Box borderWidth="1px" rounded="xl" p={4} bg="white" mt={4}>
        <Text fontSize="sm" color="gray.600" mb={2}>AI summary (demo)</Text>
        <Box as="ul" fontSize="sm" pl={5}>
          <Box as="li">Brand guess: {data.brand || "Unknown"}</Box>
          <Box as="li">Material: {Object.entries(data.material||{}).map(([k,v])=>`${v}% ${k}`).join(", ") || "Unknown"}</Box>
          <Box as="li">Condition flags: {Object.entries(data.condition||{}).filter(([,v])=>v).map(([k])=>k).join(", ") || "None reported"}</Box>
          <Box as="li">Score: {data.score}</Box>
        </Box>
      </Box>
      <RouterLink to="/">
        <Button colorScheme="blue" mt={4}>Start Over</Button>
      </RouterLink>
    </Box>
  );
}
