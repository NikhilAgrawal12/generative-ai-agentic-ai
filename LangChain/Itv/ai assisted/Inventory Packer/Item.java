import java.util.ArrayList;
import java.util.List;

public class Item {
    public final String name;
    public final int weight;
    public final int size;

    public Item(String name, int weight, int size) {
        this.name = name;
        this.weight = weight;
        this.size = size;
    }

    public static List<Item> getTestItems() {
        List<Item> items = new ArrayList<>();
        items.add(new Item("Monitor", 8, 6));
        items.add(new Item("Keyboard", 2, 3));
        items.add(new Item("Mouse", 1, 1));
        items.add(new Item("Laptop", 5, 4));
        items.add(new Item("Printer", 10, 8));
        items.add(new Item("Webcam", 1, 1));
        items.add(new Item("Speaker", 3, 3));
        items.add(new Item("Tablet", 2, 3));
        return items;
    }

    public static List<Item> getLargeItems() {
        List<Item> items = new ArrayList<>();
        for (int i = 0; i < 30; i++) {
            int w = (i % 5) + 3;
            int s = i < 15 ? 4 : 6;
            items.add(new Item(String.format("item-%03d", i), w, s));
        }
        return items;
    }
}
