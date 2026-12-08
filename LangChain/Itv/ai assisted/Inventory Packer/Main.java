/**
 * Runs your Packer. It's useful to see how Packer is called.
 * You may want to change how Packer is constructed.
 */

import java.util.*;

public class Main {
    static void banner(String legend) {
        String border = "#".repeat(legend.length() + 8);
        System.out.println(border);
        System.out.println("#   " + legend + "   #");
        System.out.println(border);
    }

    public static void main(String[] args) {
        banner("BEGIN CODE OUTPUT");

        Warehouse warehouse = new Warehouse(15, 10);
        Packer packer = new Packer(warehouse);
        List<Item> items = Item.getTestItems();

        Map<String, Integer> assignment = packer.pack(items);
        List<Map.Entry<String, Integer>> sortedEntries = new ArrayList<>(assignment.entrySet());
        sortedEntries.sort(Comparator.comparingInt(Map.Entry::getValue));
        for (Map.Entry<String, Integer> entry : sortedEntries) {
            System.out.println("  " + entry.getKey() + " -> bin " + entry.getValue());
        }
        System.out.println("Total bins used: " + warehouse.totalBins());
        System.out.println("Total items packed: " + warehouse.totalItems());

        banner("END CODE OUTPUT");
    }
}
