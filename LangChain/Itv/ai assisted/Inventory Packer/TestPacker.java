/** Tests for Packer. */

// import java.util.*;
// import static org.junit.Assert.*;
// import org.junit.Test;

// public class TestPacker {
//     @Test
//     public void testBasicPacking() {
//         Warehouse warehouse = new Warehouse(15, 10);
//         Packer packer = new Packer(warehouse);
//         List<Item> items = Item.getTestItems();
//         Map<String, Integer> assignment = packer.pack(items);
//         assertEquals("assignment size", items.size(), assignment.size());
//         for (Map.Entry<String, Integer> entry : assignment.entrySet()) {
//             Bin b = warehouse.getBins().get(entry.getValue());
//             assertTrue("weight check", b.currentWeight() <= b.weightLimit);
//             assertTrue("size check", b.currentSize() <= b.sizeLimit);
//         }
//     }

//     @Test
//     public void testMinimizesBins() {
//         Warehouse warehouse = new Warehouse(15, 10);
//         Packer packer = new Packer(warehouse);
//         List<Item> items = new ArrayList<>();
//         items.add(new Item("A", 7, 5));
//         items.add(new Item("B", 7, 5));
//         items.add(new Item("C", 7, 5));
//         items.add(new Item("D", 7, 5));
//         packer.pack(items);
//         assertEquals("minimizes bins", 2, warehouse.totalBins());
//     }

//     @Test
//     public void testLargeCatalog() {
//         Warehouse warehouse = new Warehouse(15, 10);
//         Packer packer = new Packer(warehouse);
//         List<Item> items = Item.getLargeItems();
//         packer.pack(items);
//         assertTrue("large catalog", warehouse.totalBins() > 18);
//     }
// }
