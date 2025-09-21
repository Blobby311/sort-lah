import { SimpleGrid, Button } from "@chakra-ui/react";
import { Link as RouterLink } from "react-router-dom";

const cats = [
  { id: "clothing", label: "Clothing", emoji: "👕" },
  { id: "pants", label: "Pants", emoji: "👖" },
  { id: "shoes", label: "Shoes", emoji: "👟" },
  { id: "accessories", label: "Accessories", emoji: "👜" },
];

export default function CategoryButtons() {
  return (
     <SimpleGrid columns={{ base: 2, md: 2 }} gap={4} justifyItems="center">
      {cats.map((c) => (
        <RouterLink key={c.id} to={`/wizard/${c.id}`}>
          <Button
            size="lg"
            variant="outline"
            borderColor="maroon.300"
            _hover={{ bg: "maroon.50" }}
            height="88px"
            width="160px"
            display="flex"
            flexDir="column"
            justifyContent="center"
            alignItems="center"
            fontWeight="semibold"
          >
            <span style={{ fontSize: 28, lineHeight: 1 }}>{c.emoji}</span>
            <span style={{ marginTop: 6 }}>{c.label}</span>
          </Button>
        </RouterLink>
      ))}
    </SimpleGrid>
  );
}
